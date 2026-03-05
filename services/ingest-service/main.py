"""
Svaraloka Music Lab — Ingest Service
Handles audio uploads, stores in MinIO (S3), creates DB record,
and queues analysis job to the worker.

Pipeline:
  1. Receive audio file via POST /upload
  2. Store file in MinIO (svaraloka-audio bucket)
  3. INSERT track row into PostgreSQL (status='uploaded')
  4. Push job to Redis analysis_queue
  5. Return track_id + S3 URL to caller
"""

import os
import sys
import io
import json
import uuid
import time
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

import databases
import asyncpg

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

# ─── Config ──────────────────────────────────────────────

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://svaraloka:svaraloka_secret@localhost:5432/svaraloka",
)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "localhost:9000")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "svaraloka")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "svaraloka_secret")
BUCKET_NAME = os.environ.get("MINIO_BUCKET", "svaraloka-audio")

database = databases.Database(DATABASE_URL)

# ─── MinIO client ────────────────────────────────────────

_minio = None


def _get_minio():
    """Lazy-init MinIO client + ensure bucket exists."""
    global _minio
    if _minio is not None:
        return _minio
    try:
        from minio import Minio

        _minio = Minio(
            MINIO_ENDPOINT,
            access_key=MINIO_ACCESS_KEY,
            secret_key=MINIO_SECRET_KEY,
            secure=False,
        )
        if not _minio.bucket_exists(BUCKET_NAME):
            _minio.make_bucket(BUCKET_NAME)
        print(f"✅ MinIO connected → {MINIO_ENDPOINT}/{BUCKET_NAME}")
    except Exception as exc:
        print(f"⚠️  MinIO unavailable ({exc}), uploads will use local disk")
        _minio = None
    return _minio


# ─── Redis helper ────────────────────────────────────────

_redis = None


def _get_redis():
    global _redis
    if _redis is not None:
        return _redis
    try:
        import redis

        _redis = redis.from_url(REDIS_URL, decode_responses=False)
        _redis.ping()
        print(f"✅ Redis connected → {REDIS_URL}")
    except Exception as exc:
        print(f"⚠️  Redis unavailable ({exc}), jobs will not be queued")
        _redis = None
    return _redis


# ─── Lifecycle ───────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect()
    # Pre-create DB table (idempotent)
    await _ensure_tracks_table()
    _get_minio()
    _get_redis()
    yield
    await database.disconnect()


async def _ensure_tracks_table():
    """Create tracks table if missing (same schema as api-gateway)."""
    ddl = """
    CREATE TABLE IF NOT EXISTS tracks (
        id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        title       VARCHAR(500) NOT NULL,
        file_path   TEXT,
        file_url    TEXT,
        file_size   BIGINT DEFAULT 0,
        content_type VARCHAR(100) DEFAULT 'audio/wav',
        duration    FLOAT DEFAULT 0,
        sample_rate INTEGER DEFAULT 22050,
        bpm         FLOAT DEFAULT 0,
        dominant_frequency  FLOAT DEFAULT 0,
        spectral_centroid   FLOAT DEFAULT 0,
        rms_energy          FLOAT DEFAULT 0,
        harmonic_ratio      FLOAT DEFAULT 0,
        mood_tags   TEXT[] DEFAULT '{}',
        tags        TEXT[] DEFAULT '{}',
        category    VARCHAR(100) DEFAULT 'meditation',
        method      VARCHAR(50) DEFAULT 'upload',
        status      VARCHAR(30) DEFAULT 'uploaded',
        prompt      TEXT,
        created_at  TIMESTAMP DEFAULT NOW(),
        updated_at  TIMESTAMP DEFAULT NOW()
    )
    """
    try:
        await database.execute(ddl)
    except Exception:
        pass  # table already exists


# ─── App ─────────────────────────────────────────────────

app = FastAPI(
    title="Svaraloka Ingest Service",
    description="Audio upload → S3 → DB → analysis queue",
    version="2.0.0",
    lifespan=lifespan,
)


# ─── Health ──────────────────────────────────────────────

@app.get("/health")
async def health():
    """Deep health check: DB + MinIO + Redis."""
    checks = {"service": "ingest-service"}

    # Postgres
    try:
        await database.fetch_val("SELECT 1")
        checks["postgres"] = "ok"
    except Exception as exc:
        checks["postgres"] = f"error: {exc}"

    # MinIO
    mc = _get_minio()
    checks["minio"] = "ok" if mc else "unavailable"

    # Redis
    rc = _get_redis()
    checks["redis"] = "ok" if rc else "unavailable"

    checks["status"] = "ok" if checks["postgres"] == "ok" else "degraded"
    return checks


@app.get("/metrics")
async def metrics():
    try:
        total = await database.fetch_val("SELECT COUNT(*) FROM tracks")
    except Exception:
        total = 0
    return {"service": "ingest-service", "tracks_total": total}


# ─── Upload ──────────────────────────────────────────────

ALLOWED_TYPES = {
    "audio/wav", "audio/x-wav", "audio/wave",
    "audio/mpeg", "audio/mp3",
    "audio/ogg", "audio/flac",
    "audio/x-flac", "audio/aiff",
    "application/octet-stream",   # some clients send this
}


@app.post("/upload")
async def upload(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    category: Optional[str] = Form("meditation"),
    tags: Optional[str] = Form(None),  # comma-separated
):
    """
    Upload an audio file.

    Steps:
      1. Validate content type
      2. Store in MinIO (or local fallback)
      3. INSERT track row into PostgreSQL
      4. Push analysis job onto Redis queue
      5. Return track metadata
    """
    # ── 0. Validate ──────────────────────────────────────
    ct = file.content_type or "application/octet-stream"
    if ct not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {ct}. Send audio files.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    track_id = str(uuid.uuid4())
    original_name = file.filename or "untitled.wav"
    safe_name = f"{track_id}_{original_name}"
    title = title or original_name
    tag_list = [t.strip() for t in tags.split(",")] if tags else []

    # ── 1. Store in MinIO / S3 ───────────────────────────
    s3_key = f"uploads/{safe_name}"
    file_url = None

    mc = _get_minio()
    if mc:
        try:
            mc.put_object(
                BUCKET_NAME,
                s3_key,
                io.BytesIO(content),
                length=len(content),
                content_type=ct,
            )
            file_url = f"http://{MINIO_ENDPOINT}/{BUCKET_NAME}/{s3_key}"
            print(f"  📦 Stored in S3 → {s3_key} ({len(content)} bytes)")
        except Exception as exc:
            print(f"  ⚠️  S3 upload failed ({exc}), falling back to disk")
            mc = None  # trigger fallback below

    # Fallback: local disk
    if not mc or file_url is None:
        local_dir = "/app/uploads"
        os.makedirs(local_dir, exist_ok=True)
        local_path = os.path.join(local_dir, safe_name)
        with open(local_path, "wb") as fp:
            fp.write(content)
        s3_key = local_path
        file_url = local_path
        print(f"  💾 Stored on disk → {local_path}")

    # ── 2. INSERT into PostgreSQL ────────────────────────
    try:
        await database.execute(
            """
            INSERT INTO tracks
                (id, title, file_path, file_url, file_size, content_type,
                 tags, category, method, status)
            VALUES
                (:id, :title, :fp, :url, :size, :ct,
                 :tags, :cat, 'upload', 'uploaded')
            """,
            {
                "id": track_id,
                "title": title,
                "fp": s3_key,
                "url": file_url,
                "size": len(content),
                "ct": ct,
                "tags": tag_list,
                "cat": category,
            },
        )
        print(f"  🗄️  DB row created → {track_id}")
    except Exception as exc:
        print(f"  ⚠️  DB insert failed: {exc}")
        # non-fatal: analysis worker can still process the file

    # ── 3. Queue analysis job ────────────────────────────
    job_queued = False
    rc = _get_redis()
    if rc:
        try:
            job = json.dumps({
                "track_id": track_id,
                "file_path": s3_key,
                "file_url": file_url,
                "title": title,
                "bucket": BUCKET_NAME,
                "queued_at": datetime.now(timezone.utc).isoformat(),
            })
            rc.lpush("analysis_queue", job)
            job_queued = True
            print(f"  📨 Queued analysis job for {track_id}")
        except Exception as exc:
            print(f"  ⚠️  Redis push failed: {exc}")

    # ── 4. Response ──────────────────────────────────────
    return {
        "track_id": track_id,
        "title": title,
        "file_path": s3_key,
        "file_url": file_url,
        "file_size": len(content),
        "content_type": ct,
        "category": category,
        "tags": tag_list,
        "status": "uploaded",
        "analysis_queued": job_queued,
        "message": "File uploaded successfully. Analysis will begin shortly."
        if job_queued
        else "File uploaded. Analysis worker unavailable — run it manually.",
    }


# ─── Listing (convenience) ──────────────────────────────

@app.get("/tracks")
async def list_tracks(limit: int = 50, status: Optional[str] = None):
    """List uploaded tracks with optional status filter."""
    q = "SELECT id, title, file_url, file_size, status, category, mood_tags, created_at FROM tracks"
    vals: dict = {}
    if status:
        q += " WHERE status = :status"
        vals["status"] = status
    q += " ORDER BY created_at DESC LIMIT :limit"
    vals["limit"] = limit
    rows = await database.fetch_all(q, vals)
    return {"tracks": [dict(r) for r in rows]}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8003)
