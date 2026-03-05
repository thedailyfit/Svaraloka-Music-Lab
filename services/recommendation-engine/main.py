"""
Svaraloka Music Lab — Recommendation Engine
RAG-powered music recommendations.

Flow:
  1. Embed user query → 128-dim vector
  2. Vector search in Qdrant → top-K similar tracks
  3. Retrieve metadata from results
  4. LLM generates contextual recommendation (with fallback)
  5. Return structured JSON
"""

import os
import sys
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

from rag_utils import RAGPipeline
from embedding_utils import QdrantManager
from embedding_utils.embeddings import generate_text_embedding
from frequency_tools import suggest_frequencies

# ─── Config ──────────────────────────────────────────────

QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-3.5-turbo")

# ─── App ─────────────────────────────────────────────────

app = FastAPI(
    title="Svaraloka Recommendation Engine",
    description="RAG-based meditation music recommendations",
    version="2.0.0",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_qdrant = None
_rag = None
_query_count = 0


def _get_components():
    global _qdrant, _rag
    if _rag is None:
        try:
            _qdrant = QdrantManager(url=QDRANT_URL)
            print(f"✅ Qdrant connected → {QDRANT_URL}")
        except Exception as exc:
            print(f"⚠️  Qdrant unavailable: {exc}")
            _qdrant = None
        _rag = RAGPipeline(
            qdrant_manager=_qdrant,
            embedding_fn=generate_text_embedding,
            openai_api_key=OPENAI_API_KEY,
            llm_model=LLM_MODEL,
        )
    return _rag


# ─── Models ──────────────────────────────────────────────

class RecommendRequest(BaseModel):
    query: str = Field(..., description="Natural language query, e.g. 'relaxing music for anxiety'")
    limit: int = Field(5, ge=1, le=20)
    tags: Optional[List[str]] = None
    mood: Optional[str] = None


class TrackResult(BaseModel):
    track_id: str = ""
    title: str = ""
    score: float = 0
    duration: float = 0
    bpm: float = 0
    mood_tags: List[str] = []
    tags: List[str] = []
    file_path: str = ""
    dominant_frequency: float = 0
    reason: str = ""


class RecommendResponse(BaseModel):
    query: str
    tracks: List[TrackResult]
    explanation: str
    suggested_frequencies: List[Dict[str, Any]] = []
    generation_prompt: str = ""
    can_generate: bool = True


# ─── Helpers ─────────────────────────────────────────────

MOOD_MAP = {
    "anxiety": ["calm", "peaceful", "healing"],
    "stress": ["calm", "ambient", "meditative"],
    "sleep": ["deep", "calm", "ambient"],
    "focus": ["focus", "energizing"],
    "energy": ["energizing", "motivational"],
    "healing": ["healing", "meditative"],
    "meditation": ["meditative", "calm", "deep"],
    "relaxation": ["calm", "peaceful", "ambient"],
    "creativity": ["ambient", "focus"],
    "pain": ["healing", "deep", "calm"],
}


def _extract_moods(query: str) -> List[str]:
    """Extract mood tags from a natural language query."""
    q = query.lower()
    moods = set()
    for keyword, tags in MOOD_MAP.items():
        if keyword in q:
            moods.update(tags)
    return list(moods) if moods else ["calm", "meditative"]


def _build_generation_prompt(query: str, moods: List[str]) -> str:
    """Build a music generation prompt from the recommendation query."""
    return (
        f"{query}, meditation instrumental, "
        f"{', '.join(moods)}, no vocals"
    )


# ─── Endpoints ───────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "recommendation-engine",
        "qdrant_connected": _qdrant is not None,
        "llm_available": bool(OPENAI_API_KEY),
        "queries_total": _query_count,
    }


@app.get("/metrics")
async def metrics():
    return {"service": "recommendation-engine", "queries_total": _query_count}


@app.post("/recommend", response_model=RecommendResponse)
async def recommend(request: RecommendRequest):
    """
    RAG-based music recommendation.

    Steps:
      1. Extract moods from query
      2. Generate query embedding
      3. Vector search in Qdrant
      4. Suggest healing frequencies
      5. LLM generates contextual explanation
      6. Return structured JSON
    """
    global _query_count
    _query_count += 1

    pipeline = _get_components()
    query = request.query

    # 1. Extract moods
    moods = _extract_moods(query)

    # 2-4. Run RAG pipeline (embed → search → LLM)
    rag_result = pipeline.query(
        user_query=query,
        limit=request.limit,
        tags_filter=request.tags,
    )

    # 5. Frequency suggestions
    freq_suggestions = suggest_frequencies(query)

    # 6. Build track results with reasons
    tracks = []
    for t in rag_result.get("tracks", []):
        tracks.append(TrackResult(
            track_id=t.get("track_id", ""),
            title=t.get("title", "Untitled"),
            score=round(t.get("score", 0), 3),
            duration=t.get("duration", 0),
            bpm=t.get("bpm", 0),
            mood_tags=t.get("mood_tags", []),
            tags=t.get("tags", []),
            file_path=t.get("file_path", ""),
            dominant_frequency=t.get("dominant_frequency", 0),
            reason=_track_reason(t, moods),
        ))

    # 7. Generation prompt for fallback
    gen_prompt = _build_generation_prompt(query, moods)

    return RecommendResponse(
        query=query,
        tracks=tracks,
        explanation=rag_result.get("explanation", ""),
        suggested_frequencies=[
            {"name": s.get("name", s.get("key", "")), "frequency": s.get("frequency", 0), "purpose": s.get("purpose", "")}
            for s in freq_suggestions[:5]
        ],
        generation_prompt=gen_prompt,
        can_generate=True,
    )


def _track_reason(track: dict, moods: List[str]) -> str:
    """Generate a short reason why this track was recommended."""
    t_moods = set(track.get("mood_tags", []) + track.get("tags", []))
    overlap = t_moods & set(moods)
    if overlap:
        return f"Matches your mood: {', '.join(overlap)}"
    score = track.get("score", 0)
    if score > 0.8:
        return "Very high audio similarity"
    elif score > 0.5:
        return "Good audio similarity"
    return "Related track"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
