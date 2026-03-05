"""
Svaraloka Music Lab — Analysis Worker
Picks jobs from the Redis analysis_queue, downloads audio from
MinIO, runs the full feature-extraction + embedding pipeline,
updates PostgreSQL, and indexes vectors in Qdrant.

Pipeline per job:
  1. Download audio from MinIO → local temp file
  2. Load audio (librosa / soundfile)
  3. Extract features (tempo, spectrum, harmonics, mood tags)
  4. Generate MFCC embedding (128-dim)
  5. Index embedding + payload in Qdrant
  6. UPDATE track row in PostgreSQL (features + status='analyzed')
"""

import os
import sys
import io
import json
import time
import tempfile
import threading
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

# ─── Config ──────────────────────────────────────────────

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://svaraloka:svaraloka_secret@localhost:5432/svaraloka",
)
QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "localhost:9000")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "svaraloka")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "svaraloka_secret")
DEFAULT_BUCKET = os.environ.get("MINIO_BUCKET", "svaraloka-audio")
HEALTH_PORT = int(os.environ.get("HEALTH_PORT", "8007"))

# ─── Counters (exposed via /health) ──────────────────────

_stats = {"processed": 0, "failed": 0, "in_progress": False}

# ─── Health server ───────────────────────────────────────


def _run_health_server():
    """Tiny HTTP health endpoint (stdlib only, no deps)."""
    from http.server import HTTPServer, BaseHTTPRequestHandler

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                body = json.dumps(
                    {
                        "status": "ok",
                        "service": "analysis-worker",
                        **_stats,
                    }
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):  # noqa: A002
            pass  # silence per-request access logs

    HTTPServer(("0.0.0.0", HEALTH_PORT), H).serve_forever()


# ─── MinIO helper ────────────────────────────────────────

_minio = None


def _get_minio():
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
        print(f"✅ MinIO connected → {MINIO_ENDPOINT}")
    except Exception as exc:
        print(f"⚠️  MinIO unavailable: {exc}")
    return _minio


def download_from_minio(s3_key: str, bucket: str = DEFAULT_BUCKET) -> str:
    """
    Download object from MinIO to a local temp file.
    Returns the local file path.
    """
    mc = _get_minio()
    if mc is None:
        raise RuntimeError("MinIO client not available")

    suffix = os.path.splitext(s3_key)[1] or ".wav"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir="/tmp")
    tmp_path = tmp.name
    tmp.close()

    mc.fget_object(bucket, s3_key, tmp_path)
    size = os.path.getsize(tmp_path)
    print(f"  📥 Downloaded {s3_key} → {tmp_path} ({size} bytes)")
    return tmp_path


# ─── Core analysis ───────────────────────────────────────


def do_analyze(
    track_id: str,
    file_path: str,
    title: str = "",
    bucket: str = DEFAULT_BUCKET,
    file_url: str = "",
):
    """
    Full analysis pipeline for one track.

    file_path may be either:
      • an S3 key  (e.g. "uploads/abc_song.wav")  → download first
      • a local path (e.g. "/app/uploads/song.wav") → use directly
    """
    local_path = None
    try:
        from audio_utils import load_audio, extract_metadata
        from embedding_utils import generate_mfcc_embedding

        print(f"\n🔍 ── Analyzing: {track_id}  {title}")

        # ── 1. Resolve file to local path ────────────────
        if file_path.startswith("/"):
            # Already a local path
            local_path = file_path
        else:
            # S3 key → download
            local_path = download_from_minio(file_path, bucket)

        if not os.path.exists(local_path):
            raise FileNotFoundError(f"Audio file not found: {local_path}")

        # ── 2. Load audio ────────────────────────────────
        audio_data, sr = load_audio(local_path)
        duration_s = len(audio_data) / sr
        print(f"  ✅ Loaded: {duration_s:.1f}s @ {sr} Hz")

        # ── 3. Extract features ──────────────────────────
        metadata = extract_metadata(audio_data, sr, title=title, file_path=file_path)
        print(
            f"  ✅ Features: BPM={metadata['bpm']:.0f}  "
            f"freq={metadata['dominant_frequency']:.0f} Hz  "
            f"moods={metadata['mood_tags']}"
        )

        # ── 4. Generate embedding ────────────────────────
        embedding = generate_mfcc_embedding(audio_data, sr)
        print(f"  ✅ Embedding: dim={len(embedding)}")

        # ── 5. Index in Qdrant ───────────────────────────
        _index_qdrant(track_id, embedding, metadata, file_path)

        # ── 6. Update PostgreSQL ─────────────────────────
        _update_postgres(track_id, metadata)

        print(f"  🏁 Analysis complete: {title}")
        return {"track_id": track_id, "status": "analyzed", "metadata": metadata}

    finally:
        # Clean up temp file (but not original local uploads)
        if local_path and local_path.startswith("/tmp"):
            try:
                os.unlink(local_path)
            except OSError:
                pass


# ─── Qdrant indexing ─────────────────────────────────────


def _index_qdrant(
    track_id: str,
    embedding,
    metadata: dict,
    file_path: str,
):
    try:
        from embedding_utils import QdrantManager

        q = QdrantManager(url=QDRANT_URL)
        q.index_track(
            track_id=track_id,
            embedding=embedding.tolist(),
            metadata={
                "track_id": track_id,
                "title": metadata.get("title", ""),
                "tags": metadata.get("mood_tags", []),
                "mood_tags": metadata.get("mood_tags", []),
                "bpm": metadata.get("bpm", 0),
                "duration": metadata.get("duration", 0),
                "dominant_frequency": metadata.get("dominant_frequency", 0),
                "spectral_centroid": metadata.get("spectral_centroid", 0),
                "rms_energy": metadata.get("rms_energy", 0),
                "harmonic_ratio": metadata.get("harmonic_ratio", 0),
                "file_path": file_path,
                "category": "meditation",
            },
        )
        print("  ✅ Indexed in Qdrant")
    except Exception as exc:
        print(f"  ⚠️  Qdrant indexing failed: {exc}")


# ─── PostgreSQL update ───────────────────────────────────


def _update_postgres(track_id: str, metadata: dict):
    try:
        import psycopg2

        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE tracks
            SET duration            = %s,
                sample_rate         = %s,
                bpm                 = %s,
                dominant_frequency  = %s,
                spectral_centroid   = %s,
                rms_energy          = %s,
                harmonic_ratio      = %s,
                mood_tags           = %s,
                status              = 'analyzed',
                updated_at          = NOW()
            WHERE id = %s
            """,
            (
                metadata.get("duration", 0),
                metadata.get("sample_rate", 22050),
                metadata.get("bpm", 0),
                metadata.get("dominant_frequency", 0),
                metadata.get("spectral_centroid", 0),
                metadata.get("rms_energy", 0),
                metadata.get("harmonic_ratio", 0),
                metadata.get("mood_tags", []),
                track_id,
            ),
        )
        conn.commit()
        cur.close()
        conn.close()
        print("  ✅ PostgreSQL updated (status → analyzed)")
    except Exception as exc:
        print(f"  ⚠️  DB update failed: {exc}")


# ─── Celery tasks (when celery is installed) ─────────────

try:
    from celery import Celery

    celery_app = Celery("svaraloka_analysis", broker=REDIS_URL, backend=REDIS_URL)
    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        worker_prefetch_multiplier=1,
        task_acks_late=True,
    )
    CELERY_AVAILABLE = True

    @celery_app.task(name="analyze_audio", bind=True, max_retries=3)
    def analyze_audio_task(self, track_id, file_path, title="", bucket=DEFAULT_BUCKET, **kw):
        try:
            return do_analyze(track_id, file_path, title, bucket)
        except Exception as exc:
            self.retry(exc=exc, countdown=30)

except ImportError:
    CELERY_AVAILABLE = False
    celery_app = None


# ─── Queue poller (default mode) ─────────────────────────


def poll_queue():
    """Block-pop jobs from Redis analysis_queue and process them."""
    import redis

    r = redis.from_url(REDIS_URL, decode_responses=True)
    print("🔄 Analysis worker polling for jobs (BLPOP)...")

    while True:
        try:
            # BLPOP blocks until a job arrives (timeout 5s so we stay responsive)
            result = r.blpop("analysis_queue", timeout=5)
            if result is None:
                continue  # timeout, loop again

            _, raw = result
            job = json.loads(raw)

            _stats["in_progress"] = True
            try:
                do_analyze(
                    track_id=job["track_id"],
                    file_path=job["file_path"],
                    title=job.get("title", ""),
                    bucket=job.get("bucket", DEFAULT_BUCKET),
                    file_url=job.get("file_url", ""),
                )
                _stats["processed"] += 1
            except Exception:
                _stats["failed"] += 1
                traceback.print_exc()
            finally:
                _stats["in_progress"] = False

        except KeyboardInterrupt:
            print("\n👋 Worker stopped gracefully")
            break
        except Exception as exc:
            print(f"⚠️  Poller error: {exc}")
            time.sleep(3)


# ─── Entrypoint ──────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Svaraloka Analysis Worker")
    parser.add_argument("--mode", choices=["celery", "poll"], default="poll")
    args = parser.parse_args()

    # Health server in background thread
    threading.Thread(target=_run_health_server, daemon=True).start()
    print(f"🩺 Health endpoint → http://0.0.0.0:{HEALTH_PORT}/health")

    if args.mode == "celery" and CELERY_AVAILABLE:
        celery_app.worker_main(["worker", "--loglevel=info", "-c", "2"])
    else:
        poll_queue()
