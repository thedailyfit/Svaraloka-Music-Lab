"""
Svaraloka Music Lab - API Gateway
Central API gateway that routes requests to microservices.
"""

import os
import json
import httpx
from fastapi import FastAPI, HTTPException, UploadFile, File, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List
from contextlib import asynccontextmanager
import databases
import uuid
from datetime import datetime
from auth import get_current_user, require_admin, create_token, AuthUser

# Configuration
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://svaraloka:svaraloka_secret@localhost:5432/svaraloka")
MUSIC_GENERATOR_URL = os.environ.get("MUSIC_GENERATOR_URL", "http://localhost:8001")
BINAURAL_ENGINE_URL = os.environ.get("BINAURAL_ENGINE_URL", "http://localhost:8002")
INGEST_SERVICE_URL = os.environ.get("INGEST_SERVICE_URL", "http://localhost:8003")
RECOMMENDATION_ENGINE_URL = os.environ.get("RECOMMENDATION_ENGINE_URL", "http://localhost:8004")
AGENT_SERVICE_URL = os.environ.get("AGENT_SERVICE_URL", "http://localhost:8005")
ADMIN_SERVICE_URL = os.environ.get("ADMIN_SERVICE_URL", "http://localhost:8006")

database = databases.Database(DATABASE_URL)


# ─── Lifecycle ────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect()
    # Create tables if needed
    await _init_db()
    yield
    await database.disconnect()


async def _init_db():
    """Initialize database tables."""
    query = """
    CREATE TABLE IF NOT EXISTS tracks (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        title VARCHAR(500) NOT NULL,
        file_path TEXT,
        file_url TEXT,
        duration FLOAT DEFAULT 0,
        sample_rate INTEGER DEFAULT 22050,
        bpm FLOAT DEFAULT 0,
        dominant_frequency FLOAT DEFAULT 0,
        spectral_centroid FLOAT DEFAULT 0,
        rms_energy FLOAT DEFAULT 0,
        harmonic_ratio FLOAT DEFAULT 0,
        mood_tags TEXT[] DEFAULT '{}',
        tags TEXT[] DEFAULT '{}',
        category VARCHAR(100) DEFAULT 'meditation',
        method VARCHAR(50) DEFAULT 'upload',
        prompt TEXT,
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW()
    );

    CREATE TABLE IF NOT EXISTS sessions (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        title VARCHAR(500) NOT NULL,
        description TEXT,
        total_duration INTEGER DEFAULT 0,
        phases JSONB DEFAULT '[]',
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    for statement in query.strip().split(";"):
        statement = statement.strip()
        if statement:
            try:
                await database.execute(statement)
            except Exception:
                pass


# ─── App ──────────────────────────────────────────────────

app = FastAPI(
    title="Svaraloka Music Lab",
    description="AI-Powered Meditation Music Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Models ───────────────────────────────────────────────

class GenerateRequest(BaseModel):
    prompt: str = Field(..., description="Music generation prompt")
    duration: int = Field(30, ge=5, le=1200, description="Duration in seconds")
    frequency: Optional[float] = Field(None, ge=1.0, le=20000.0, description="Base frequency in Hz")
    style: Optional[str] = Field(None, description="Style preset: ambient, meditation, healing, etc.")
    format: str = Field("wav", description="Output format")

class BinauralRequest(BaseModel):
    base_frequency: float = Field(200, ge=20, le=1000)
    beat_frequency: float = Field(6, ge=0.5, le=80)
    duration: int = Field(300, ge=5, le=3600)
    wave_type: Optional[str] = Field(None, description="delta/theta/alpha/beta/gamma")
    title: Optional[str] = None

class RecommendRequest(BaseModel):
    query: str = Field(..., description="Natural language query")
    limit: int = Field(5, ge=1, le=20)
    tags: Optional[List[str]] = None

class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    session_id: Optional[str] = None

class SessionRequest(BaseModel):
    title: str = Field(..., description="Session title")
    total_duration: int = Field(1800, description="Total duration in seconds")
    intention: str = Field("deep meditation", description="Meditation intention")

class TrackUpdate(BaseModel):
    title: Optional[str] = None
    tags: Optional[List[str]] = None
    mood_tags: Optional[List[str]] = None
    category: Optional[str] = None


# ─── Authentication ───────────────────────────────────────

@app.post("/api/auth/token")
async def get_token(user_id: str = "demo-user", role: str = "user"):
    """Issue a JWT token (development endpoint)."""
    token = create_token(user_id=user_id, role=role)
    return {"access_token": token, "token_type": "bearer", "user_id": user_id, "role": role}


# ─── Health ───────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "api-gateway", "timestamp": datetime.utcnow().isoformat()}


@app.get("/metrics")
async def metrics():
    """Prometheus-compatible metrics endpoint."""
    try:
        count = await database.fetch_val("SELECT COUNT(*) FROM tracks")
    except Exception:
        count = 0
    return {
        "tracks_total": count,
        "service": "api-gateway",
    }


# ─── Tracks ──────────────────────────────────────────────

@app.get("/api/tracks")
async def list_tracks(
    category: Optional[str] = None,
    tag: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
):
    """List all tracks with optional filtering."""
    query = "SELECT * FROM tracks"
    conditions = []
    values = {}

    if category:
        conditions.append("category = :category")
        values["category"] = category
    if tag:
        conditions.append(":tag = ANY(tags)")
        values["tag"] = tag

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
    values["limit"] = limit
    values["offset"] = offset

    rows = await database.fetch_all(query, values)
    return {
        "tracks": [dict(r) for r in rows],
        "total": len(rows),
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/tracks/{track_id}")
async def get_track(track_id: str):
    """Get a single track by ID."""
    row = await database.fetch_one("SELECT * FROM tracks WHERE id = :id", {"id": track_id})
    if not row:
        raise HTTPException(status_code=404, detail="Track not found")
    return dict(row)


# ─── Upload ──────────────────────────────────────────────

@app.post("/api/upload")
async def upload_audio(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    category: Optional[str] = None,
    tags: Optional[str] = None,
):
    """Upload an audio file for processing via ingest pipeline."""
    try:
        content = await file.read()
        async with httpx.AsyncClient(timeout=60.0) as client:
            files = {"file": (file.filename, content, file.content_type)}
            data = {"title": title or file.filename}
            if category:
                data["category"] = category
            if tags:
                data["tags"] = tags
            response = await client.post(
                f"{INGEST_SERVICE_URL}/upload", files=files, data=data
            )
            result = response.json()

            # If ingest succeeded, also store the track in our gateway DB
            if result.get("track_id"):
                try:
                    await database.execute(
                        """INSERT INTO tracks (id, title, file_path, file_url,
                                category, method, prompt)
                           VALUES (:id, :title, :fp, :url, :cat, 'upload', '')
                           ON CONFLICT (id) DO NOTHING""",
                        {
                            "id": result["track_id"],
                            "title": result.get("title", file.filename),
                            "fp": result.get("file_path", ""),
                            "url": result.get("file_url", ""),
                            "cat": result.get("category", "meditation"),
                        },
                    )
                except Exception:
                    pass  # ingest service already inserted the row

            return result
    except httpx.ConnectError:
        track_id = str(uuid.uuid4())
        return {
            "track_id": track_id,
            "title": title or file.filename,
            "status": "queued",
            "message": "Ingest service unavailable. File not stored.",
        }


# ─── Music Generation ───────────────────────────────────

@app.post("/api/generate")
async def generate_music(request: GenerateRequest):
    """Generate meditation music from a text prompt.

    The music-generator service handles the full pipeline:
      generate audio → upload to S3 → insert DB → index Qdrant
    """
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            payload = {
                "prompt": request.prompt,
                "duration": request.duration,
                "format": request.format,
            }
            if request.frequency is not None:
                payload["frequency"] = request.frequency
            if request.style is not None:
                payload["style"] = request.style

            response = await client.post(
                f"{MUSIC_GENERATOR_URL}/generate",
                json=payload,
            )
            return response.json()
    except httpx.ConnectError:
        return {
            "status": "error",
            "message": "Music generator service unavailable. Please ensure it is running.",
            "prompt": request.prompt,
        }


@app.post("/api/generate/infinite")
async def generate_infinite(
    style: str = "meditation",
    duration: int = 300,
    key: str = "C",
    brainwave: str = "theta",
    nature_sounds: str = "rain,wind",
    carrier_freq: float = 200.0,
):
    """Generate infinite, never-repeating procedural meditation music using the 10x Advanced Engine.

    Styles: meditation, sleep, focus, healing, nature, spiritual
    Brainwaves: delta, theta, alpha, beta, gamma
    Nature: rain, wind, water, forest, ocean (comma-separated)
    """
    try:
        import sys
        sys.path.insert(0, "/app/libs")
        from procedural.v2_engine import SessionManager

        # Context mapping
        goal_mapping = {
            "meditation": "meditation",
            "sleep": "sleep",
            "focus": "focus",
            "healing": "meditation",
            "nature": "meditation",
            "spiritual": "meditation"
        }
        
        ctx_data = {
            "goal": goal_mapping.get(style, "meditation"),
            "time": "day"
        }

        # Initialize the 10x Advanced Session Manager
        session_manager = SessionManager(root_key=key, ctx_data=ctx_data, sr=44100)
        
        # Override specific user requests via context modification
        bw_map = {"delta": 2.0, "theta": 6.0, "alpha": 10.0, "beta": 15.0, "gamma": 40.0}
        session_manager.ctx["brainwave_target"] = bw_map.get(brainwave, 6.0)
        session_manager.ctx["binaural_carrier"] = float(carrier_freq)

        output_dir = "/app/output"
        os.makedirs(output_dir, exist_ok=True)
        filename = f"advanced_infinite_{style}_{key}_{brainwave}_{uuid.uuid4().hex[:8]}.wav"
        output_path = os.path.join(output_dir, filename)

        # Render the full stream
        full_audio = session_manager.render_stream(
            total_duration_minutes=duration / 60.0,
            output_file=output_path
        )
        
        result = {
            "duration": len(full_audio) / 44100 if full_audio is not None else duration,
            "sample_rate": 44100,
            "chunks": int(duration / 30.0)
        }

        # Store in database
        try:
            track_id = str(uuid.uuid4())
            await database.execute(
                """INSERT INTO tracks (id, title, file_path, duration, category, method, prompt)
                   VALUES (:id, :title, :fp, :dur, :cat, :method, :prompt)""",
                {
                    "id": track_id,
                    "title": f"Infinite {style.title()} — {key} {brainwave}",
                    "fp": output_path,
                    "dur": result.get("duration", duration),
                    "cat": style,
                    "method": "procedural",
                    "prompt": f"{style} {key} {brainwave} {nature_sounds}",
                },
            )
            result["track_id"] = track_id
        except Exception:
            pass

        result["status"] = "completed"
        result["filename"] = filename
        result["method"] = "procedural"
        result["style"] = style
        result["key"] = key
        result["brainwave"] = brainwave
        result["nature_sounds"] = nature_sounds.split(",")
        return result

    except ImportError:
        return {"status": "error", "message": "Procedural engine not available"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate-binaural")
async def generate_binaural(request: BinauralRequest):
    """Generate a binaural beat audio file."""
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{BINAURAL_ENGINE_URL}/generate",
                json=request.model_dump(),
            )
            result = response.json()

            if "file_path" in result:
                await _store_track(result, f"Binaural {request.wave_type or 'custom'}")

            return result
    except httpx.ConnectError:
        return {
            "status": "error",
            "message": "Binaural engine service unavailable.",
        }


# ─── Recommendations ────────────────────────────────────

@app.post("/api/recommend")
async def recommend(request: RecommendRequest):
    """Get AI-powered music recommendations."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{RECOMMENDATION_ENGINE_URL}/recommend",
                json=request.model_dump(),
            )
            return response.json()
    except httpx.ConnectError:
        return {
            "query": request.query,
            "tracks": [],
            "explanation": "Recommendation engine unavailable. Try browsing the library directly.",
        }


# ─── AI Agent Chat ───────────────────────────────────────

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """Chat with the AI meditation music advisor."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{AGENT_SERVICE_URL}/chat",
                json=request.model_dump(),
            )
            return response.json()
    except httpx.ConnectError:
        return {
            "message": request.message,
            "response": "AI advisor is currently unavailable. Please try again later or browse our meditation library.",
            "tracks": [],
        }


# ─── Sessions ───────────────────────────────────────────

@app.post("/api/sessions")
async def create_session(request: SessionRequest):
    """Create a structured meditation session."""
    # Build session phases
    total = request.total_duration
    phases = [
        {
            "name": "Intro Ambience",
            "duration": int(total * 0.15),
            "description": "Gentle introduction with ambient sounds",
            "type": "ambient",
        },
        {
            "name": "Deepening",
            "duration": int(total * 0.15),
            "description": "Transition to deeper meditation with binaural beats",
            "type": "transition",
        },
        {
            "name": "Deep Meditation",
            "duration": int(total * 0.50),
            "description": f"Core meditation phase - {request.intention}",
            "type": "deep",
        },
        {
            "name": "Gentle Return",
            "duration": int(total * 0.15),
            "description": "Slowly returning to awareness",
            "type": "transition",
        },
        {
            "name": "Closing",
            "duration": int(total * 0.05),
            "description": "Final moments with soft bells or chimes",
            "type": "closing",
        },
    ]

    session_id = str(uuid.uuid4())
    try:
        import json as json_lib
        await database.execute(
            """INSERT INTO sessions (id, title, description, total_duration, phases)
               VALUES (:id, :title, :desc, :dur, :phases)""",
            {
                "id": session_id,
                "title": request.title,
                "desc": request.intention,
                "dur": total,
                "phases": json_lib.dumps(phases),
            },
        )
    except Exception:
        pass

    return {
        "session_id": session_id,
        "title": request.title,
        "total_duration": total,
        "intention": request.intention,
        "phases": phases,
    }


@app.get("/api/sessions")
async def list_sessions():
    """List all meditation sessions."""
    try:
        rows = await database.fetch_all("SELECT * FROM sessions ORDER BY created_at DESC")
        return {"sessions": [dict(r) for r in rows]}
    except Exception:
        return {"sessions": []}


# ─── Admin ───────────────────────────────────────────────

@app.get("/api/admin/tracks")
async def admin_list_tracks(limit: int = 100):
    """Admin: list all tracks with full details."""
    try:
        rows = await database.fetch_all("SELECT * FROM tracks ORDER BY created_at DESC LIMIT :limit", {"limit": limit})
        return {"tracks": [dict(r) for r in rows]}
    except Exception:
        return {"tracks": []}


@app.put("/api/admin/tracks/{track_id}")
async def admin_update_track(track_id: str, update: TrackUpdate):
    """Admin: update track metadata."""
    updates = []
    values = {"id": track_id}

    if update.title is not None:
        updates.append("title = :title")
        values["title"] = update.title
    if update.tags is not None:
        updates.append("tags = :tags")
        values["tags"] = update.tags
    if update.mood_tags is not None:
        updates.append("mood_tags = :mood_tags")
        values["mood_tags"] = update.mood_tags
    if update.category is not None:
        updates.append("category = :category")
        values["category"] = update.category

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    updates.append("updated_at = NOW()")
    query = f"UPDATE tracks SET {', '.join(updates)} WHERE id = :id"
    await database.execute(query, values)

    return {"track_id": track_id, "status": "updated"}


@app.delete("/api/admin/tracks/{track_id}")
async def admin_delete_track(track_id: str):
    """Admin: delete a track."""
    await database.execute("DELETE FROM tracks WHERE id = :id", {"id": track_id})
    return {"track_id": track_id, "status": "deleted"}


# ─── Frequencies Reference ──────────────────────────────

@app.get("/api/frequencies")
async def get_frequencies():
    """Get meditation frequency reference tables."""
    from frequency_tools import CHAKRA_FREQUENCIES, SOLFEGGIO_FREQUENCIES
    from frequency_tools.binaural import BRAINWAVE_TABLE
    return {
        "chakra": CHAKRA_FREQUENCIES,
        "solfeggio": SOLFEGGIO_FREQUENCIES,
        "brainwave": BRAINWAVE_TABLE,
    }


# ─── Personalization & Analytics ─────────────────────────

@app.post("/api/events")
async def track_user_event(
    event_type: str,
    track_id: Optional[str] = None,
    user_id: str = "dev-user",
    metadata: Optional[dict] = None,
):
    """Track a user event (play, like, skip, generate, etc.)."""
    try:
        await database.execute(
            """INSERT INTO user_events (user_id, event_type, track_id, metadata)
               VALUES (:uid, :evt, :tid, :meta)""",
            {"uid": user_id, "evt": event_type, "tid": track_id,
             "meta": json.dumps(metadata or {})},
        )
        return {"status": "tracked", "event_type": event_type}
    except Exception as e:
        return {"status": "ok", "note": "event tracking tables not yet initialized"}


@app.get("/api/user/{user_id}/stats")
async def get_user_stats(user_id: str):
    """Get user analytics (plays, likes, top tracks, mood)."""
    try:
        plays = await database.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE user_id = :uid AND event_type = 'play'",
            {"uid": user_id},
        ) or 0
        likes = await database.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE user_id = :uid AND event_type = 'like'",
            {"uid": user_id},
        ) or 0
        return {"user_id": user_id, "total_plays": plays, "total_likes": likes}
    except Exception:
        return {"user_id": user_id, "total_plays": 0, "total_likes": 0, "note": "tables not initialized"}


@app.post("/api/mood")
async def log_mood(
    user_id: str = "dev-user",
    mood_before: str = "neutral",
    mood_after: Optional[str] = None,
    stress_before: int = 5,
    stress_after: Optional[int] = None,
):
    """Log mood before/after meditation."""
    try:
        await database.execute(
            """INSERT INTO mood_logs (user_id, mood_before, mood_after, stress_before, stress_after)
               VALUES (:uid, :mb, :ma, :sb, :sa)""",
            {"uid": user_id, "mb": mood_before, "ma": mood_after,
             "sb": stress_before, "sa": stress_after},
        )
        return {"status": "logged", "mood_before": mood_before, "mood_after": mood_after}
    except Exception:
        return {"status": "ok", "note": "mood_logs table not yet initialized"}


@app.get("/api/analytics/platform")
async def platform_analytics():
    """Get platform-wide analytics."""
    try:
        tracks = await database.fetch_val("SELECT COUNT(*) FROM tracks") or 0
        users = 0
        events = 0
        try:
            users = await database.fetch_val("SELECT COUNT(*) FROM users") or 0
            events = await database.fetch_val("SELECT COUNT(*) FROM user_events") or 0
        except Exception:
            pass
        return {"total_tracks": tracks, "total_users": users, "total_events": events}
    except Exception:
        return {"total_tracks": 0, "total_users": 0, "total_events": 0}


@app.get("/api/analytics/popular")
async def popular_tracks(limit: int = 10):
    """Get most popular tracks."""
    try:
        rows = await database.fetch_all(
            """SELECT t.id, t.title, t.category, COUNT(*) as play_count
               FROM user_events e JOIN tracks t ON t.id = e.track_id
               WHERE e.event_type = 'play'
               GROUP BY t.id, t.title, t.category
               ORDER BY play_count DESC LIMIT :lim""",
            {"lim": limit},
        )
        return {"tracks": [dict(r) for r in rows]}
    except Exception:
        return {"tracks": [], "note": "analytics tables not initialized"}


# ─── Adaptive Music ─────────────────────────────────────

@app.post("/api/adaptive/update")
async def adaptive_update(
    heart_rate: float = 70,
    breathing_rate: float = 12,
    goal: str = "meditation",
):
    """Feed biometric data and get adjusted music parameters."""
    try:
        from adaptive import AdaptiveController
        controller = AdaptiveController(goal=goal)
        result = controller.update_biometrics(
            heart_rate=heart_rate,
            breathing_rate=breathing_rate,
        )
        return result
    except ImportError:
        return {"error": "adaptive module not available"}


# ─── Pipeline Status ────────────────────────────────────

@app.get("/api/pipeline/status")
async def pipeline_status():
    """Get data pipeline queue status."""
    try:
        from pipeline import PipelineOrchestrator
        orch = PipelineOrchestrator()
        return {"queues": orch.get_pipeline_status()}
    except Exception:
        return {"queues": {}, "note": "pipeline not connected"}


# ─── Helpers ─────────────────────────────────────────────

async def _store_track(result: dict, prompt: str):
    """Store a generated track in the database."""
    try:
        track_id = str(uuid.uuid4())
        await database.execute(
            """INSERT INTO tracks (id, title, file_path, duration, sample_rate, bpm,
                    dominant_frequency, mood_tags, tags, category, method, prompt)
               VALUES (:id, :title, :fp, :dur, :sr, :bpm, :freq, :moods, :tags, :cat, :method, :prompt)""",
            {
                "id": track_id,
                "title": result.get("title", prompt[:100]),
                "fp": result.get("file_path", ""),
                "dur": result.get("duration", 0),
                "sr": result.get("sample_rate", 22050),
                "bpm": result.get("bpm", 0),
                "freq": result.get("base_frequency", result.get("dominant_frequency", 0)),
                "moods": result.get("mood_tags", []),
                "tags": result.get("use_cases", result.get("tags", [])),
                "cat": result.get("category", "meditation"),
                "method": result.get("method", "generated"),
                "prompt": prompt,
            },
        )
    except Exception:
        pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
