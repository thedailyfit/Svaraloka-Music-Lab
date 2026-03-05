"""
Svaraloka Music Lab — Music Generator Service
AI music generation using MusicGen or fallback DSP synthesis.

POST /generate
  Input:  prompt, duration, frequency, style
  Output: generated audio stored in S3, metadata + embedding indexed

Supports 10 style presets:
  ambient, meditation, healing, chakra, nature, binaural,
  drone, motivational, sleep, focus
"""

import io
import os
import sys
import json
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

from music_generation import MusicGenerator

# ─── Config ──────────────────────────────────────────────

OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "/app/output")
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://svaraloka:svaraloka_secret@localhost:5432/svaraloka",
)
QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
MINIO_ENDPOINT = os.environ.get("MINIO_ENDPOINT", "localhost:9000")
MINIO_ACCESS_KEY = os.environ.get("MINIO_ACCESS_KEY", "svaraloka")
MINIO_SECRET_KEY = os.environ.get("MINIO_SECRET_KEY", "svaraloka_secret")
BUCKET_NAME = os.environ.get("MINIO_BUCKET", "svaraloka-audio")

generator = MusicGenerator(output_dir=OUTPUT_DIR)

# ─── App ─────────────────────────────────────────────────

app = FastAPI(
    title="Svaraloka Music Generator",
    description="AI music generation via MusicGen + fallback synthesis",
    version="2.0.0",
)


# ─── Request / Response models ───────────────────────────

VALID_STYLES = [
    "ambient", "meditation", "healing", "chakra", "nature",
    "binaural", "drone", "motivational", "sleep", "focus",
]


class GenerateRequest(BaseModel):
    prompt: str = Field(
        ..., description="Text description of desired music", min_length=2, max_length=500
    )
    duration: int = Field(
        30, ge=5, le=1200, description="Duration in seconds (5–1200)"
    )
    frequency: Optional[float] = Field(
        None, ge=1.0, le=20000.0,
        description="Base frequency in Hz (e.g. 432 for A432 tuning, 528 for healing)"
    )
    style: Optional[str] = Field(
        None,
        description="Style preset: ambient, meditation, healing, chakra, nature, binaural, drone, motivational, sleep, focus"
    )
    format: str = Field("wav", description="Output format")


class GenerateResponse(BaseModel):
    status: str
    track_id: str
    title: str
    file_path: str
    file_url: Optional[str] = None
    duration: int
    sample_rate: int
    method: str
    prompt: str
    enriched_prompt: str
    frequency: Optional[float] = None
    style: Optional[str] = None
    mood_tags: List[str] = []
    dominant_frequency: float = 0
    category: str = "meditation"
    message: str = ""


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
        if not _minio.bucket_exists(BUCKET_NAME):
            _minio.make_bucket(BUCKET_NAME)
        print(f"✅ MinIO connected → {MINIO_ENDPOINT}/{BUCKET_NAME}")
    except Exception as exc:
        print(f"⚠️  MinIO unavailable: {exc}")
        _minio = None
    return _minio


def _upload_to_s3(local_path: str, filename: str) -> Optional[str]:
    """Upload local file to MinIO. Returns S3 URL or None."""
    mc = _get_minio()
    if mc is None:
        return None
    try:
        s3_key = f"generated/{filename}"
        file_size = os.path.getsize(local_path)
        with open(local_path, "rb") as fp:
            mc.put_object(
                BUCKET_NAME,
                s3_key,
                fp,
                length=file_size,
                content_type="audio/wav",
            )
        url = f"http://{MINIO_ENDPOINT}/{BUCKET_NAME}/{s3_key}"
        print(f"  📦 Uploaded to S3 → {s3_key} ({file_size} bytes)")
        return url
    except Exception as exc:
        print(f"  ⚠️  S3 upload failed: {exc}")
        return None


# ─── DB + Qdrant helpers ────────────────────────────────

def _store_metadata(track_id: str, result: dict, file_url: Optional[str]):
    """INSERT track row into PostgreSQL."""
    try:
        import psycopg2

        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO tracks
                (id, title, file_path, file_url, duration, sample_rate,
                 bpm, dominant_frequency, mood_tags, category, method, prompt, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'analyzed')
            ON CONFLICT (id) DO NOTHING
            """,
            (
                track_id,
                result.get("prompt", "")[:100],
                result.get("file_path", ""),
                file_url or "",
                result.get("duration", 0),
                result.get("sample_rate", 22050),
                result.get("bpm", 0),
                result.get("dominant_frequency", 0),
                result.get("mood_tags", []),
                result.get("category", "meditation"),
                result.get("method", "generated"),
                result.get("original_prompt", result.get("prompt", "")),
            ),
        )
        conn.commit()
        cur.close()
        conn.close()
        print(f"  🗄️  DB row created → {track_id}")
    except Exception as exc:
        print(f"  ⚠️  DB insert failed: {exc}")


def _index_qdrant(track_id: str, local_path: str, result: dict):
    """Generate embedding and index in Qdrant."""
    try:
        from audio_utils import load_audio
        from embedding_utils import generate_mfcc_embedding, QdrantManager

        audio_data, sr = load_audio(local_path)
        embedding = generate_mfcc_embedding(audio_data, sr)

        q = QdrantManager(url=QDRANT_URL)
        q.index_track(
            track_id=track_id,
            embedding=embedding.tolist(),
            metadata={
                "track_id": track_id,
                "title": result.get("prompt", "")[:100],
                "tags": result.get("mood_tags", []),
                "mood_tags": result.get("mood_tags", []),
                "bpm": result.get("bpm", 0),
                "duration": result.get("duration", 0),
                "dominant_frequency": result.get("dominant_frequency", 0),
                "file_path": result.get("file_path", ""),
                "category": "meditation",
                "method": result.get("method", "generated"),
            },
        )
        print(f"  🔍 Indexed in Qdrant (dim={len(embedding)})")
    except Exception as exc:
        print(f"  ⚠️  Qdrant indexing failed: {exc}")


# ─── Endpoints ───────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "music-generator",
        "ai_available": generator.is_ai_available,
        "method": "musicgen" if generator.is_ai_available else "fallback_synthesis",
        "generations_total": generator.generation_count,
    }


@app.get("/metrics")
async def metrics():
    return {
        "service": "music-generator",
        "generations_total": generator.generation_count,
        "ai_available": generator.is_ai_available,
    }


@app.get("/styles")
async def list_styles():
    """List available style presets."""
    return {
        "styles": VALID_STYLES,
        "description": {
            "ambient": "Atmospheric, dreamy pads with slow evolution",
            "meditation": "Om-frequency based peaceful tones",
            "healing": "Solfeggio healing frequencies (528Hz, 396Hz, 639Hz)",
            "chakra": "Chakra-aligned resonant tones",
            "nature": "Nature-inspired organic textures with noise",
            "binaural": "Stereo binaural beat tones for brainwave entrainment",
            "drone": "Deep sustained low-frequency drones",
            "motivational": "Uplifting cinematic instrumental textures",
            "sleep": "Very gentle, barely audible sleep tones",
            "focus": "Binaural-based focus/concentration patterns",
        },
    }


@app.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """
    Generate meditation music from a text prompt.

    Pipeline:
      1. Generate audio (MusicGen or fallback synthesis)
      2. Upload WAV to MinIO (S3)
      3. Store metadata in PostgreSQL
      4. Generate embedding + index in Qdrant
      5. Return result with track_id and file_url
    """
    # Validate style
    if request.style and request.style.lower() not in VALID_STYLES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid style '{request.style}'. Valid: {VALID_STYLES}",
        )

    track_id = str(uuid.uuid4())

    print(f"\n🎵 ── Generating: {request.prompt[:60]}...")
    print(f"   duration={request.duration}s  freq={request.frequency}  style={request.style}")

    # ── 1. Generate audio ────────────────────────────────
    try:
        result = generator.generate(
            prompt=request.prompt,
            duration=request.duration,
            frequency=request.frequency,
            style=request.style,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Generation failed: {exc}")

    local_path = result["file_path"]
    filename = result["filename"]

    # ── 2. Upload to S3 ──────────────────────────────────
    file_url = _upload_to_s3(local_path, filename)

    # ── 3. Store metadata in PostgreSQL ──────────────────
    _store_metadata(track_id, result, file_url)

    # ── 4. Index in Qdrant ───────────────────────────────
    _index_qdrant(track_id, local_path, result)

    # ── 5. Build response ────────────────────────────────
    print(f"   ✅ Done → track_id={track_id}  method={result['method']}")

    return GenerateResponse(
        status="completed",
        track_id=track_id,
        title=request.prompt[:100],
        file_path=result.get("file_path", ""),
        file_url=file_url,
        duration=result.get("duration", request.duration),
        sample_rate=result.get("sample_rate", 22050),
        method=result.get("method", "unknown"),
        prompt=request.prompt,
        enriched_prompt=result.get("enriched_prompt", request.prompt),
        frequency=request.frequency,
        style=request.style,
        mood_tags=result.get("mood_tags", []),
        dominant_frequency=result.get("dominant_frequency", 0),
        category=result.get("category", "meditation"),
        message=(
            f"Generated {result.get('duration', request.duration)}s of "
            f"meditation music using {result.get('method', 'synthesis')}"
        ),
    )


@app.get("/download/{filename}")
async def download(filename: str):
    """Download a generated audio file from local disk."""
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path, media_type="audio/wav", filename=filename)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
