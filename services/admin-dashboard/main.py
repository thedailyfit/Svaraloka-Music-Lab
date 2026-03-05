"""
Svaraloka Music Lab - Admin Dashboard Backend
CRUD operations for tracks, metadata, and monitoring.
"""

import os
import sys
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

app = FastAPI(title="Svaraloka Admin Dashboard", version="1.0.0")

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://svaraloka:svaraloka_secret@localhost:5432/svaraloka")
QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")


class TrackUpdate(BaseModel):
    title: Optional[str] = None
    tags: Optional[List[str]] = None
    mood_tags: Optional[List[str]] = None
    category: Optional[str] = None


class SystemStats(BaseModel):
    total_tracks: int = 0
    total_generated: int = 0
    total_binaural: int = 0
    total_uploaded: int = 0
    vector_count: int = 0


@app.get("/health")
async def health():
    return {"status": "ok", "service": "admin-dashboard"}


@app.get("/metrics")
async def metrics():
    return {"service": "admin-dashboard"}


@app.get("/admin/stats")
async def get_stats():
    """Get system statistics."""
    stats = {
        "total_tracks": 0,
        "total_generated": 0,
        "total_binaural": 0,
        "total_uploaded": 0,
        "vector_count": 0,
    }

    # Query PostgreSQL
    try:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM tracks")
        stats["total_tracks"] = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tracks WHERE method = 'fallback_synthesis' OR method = 'musicgen'")
        stats["total_generated"] = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tracks WHERE method = 'binaural_synthesis'")
        stats["total_binaural"] = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tracks WHERE method = 'upload'")
        stats["total_uploaded"] = cur.fetchone()[0]

        cur.close()
        conn.close()
    except Exception:
        pass

    # Query Qdrant
    try:
        from embedding_utils import QdrantManager
        qdrant = QdrantManager(url=QDRANT_URL)
        info = qdrant.get_collection_info()
        stats["vector_count"] = info.get("points_count", 0)
    except Exception:
        pass

    return stats


@app.get("/admin/tracks")
async def list_tracks():
    """List all tracks for admin."""
    try:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM tracks ORDER BY created_at DESC LIMIT 200")
        tracks = cur.fetchall()
        cur.close()
        conn.close()
        return {"tracks": [dict(t) for t in tracks]}
    except Exception as e:
        return {"tracks": [], "error": str(e)}


@app.put("/admin/tracks/{track_id}")
async def update_track(track_id: str, update: TrackUpdate):
    """Update track metadata."""
    try:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()

        updates = []
        params = []
        if update.title is not None:
            updates.append("title = %s")
            params.append(update.title)
        if update.tags is not None:
            updates.append("tags = %s")
            params.append(update.tags)
        if update.mood_tags is not None:
            updates.append("mood_tags = %s")
            params.append(update.mood_tags)
        if update.category is not None:
            updates.append("category = %s")
            params.append(update.category)

        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")

        updates.append("updated_at = NOW()")
        params.append(track_id)

        query = f"UPDATE tracks SET {', '.join(updates)} WHERE id = %s"
        cur.execute(query, params)
        conn.commit()
        cur.close()
        conn.close()

        return {"track_id": track_id, "status": "updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/admin/tracks/{track_id}")
async def delete_track(track_id: str):
    """Delete a track."""
    try:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("DELETE FROM tracks WHERE id = %s", (track_id,))
        conn.commit()
        cur.close()
        conn.close()

        # Also remove from Qdrant
        try:
            from embedding_utils import QdrantManager
            qdrant = QdrantManager(url=QDRANT_URL)
            qdrant.delete_track(track_id)
        except Exception:
            pass

        return {"track_id": track_id, "status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/embeddings")
async def view_embeddings():
    """View embedding collection info."""
    try:
        from embedding_utils import QdrantManager
        qdrant = QdrantManager(url=QDRANT_URL)
        info = qdrant.get_collection_info()
        tracks = qdrant.get_all_tracks(limit=20)
        return {"collection": info, "sample_tracks": tracks}
    except Exception as e:
        return {"error": str(e), "collection": {}, "sample_tracks": []}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)
