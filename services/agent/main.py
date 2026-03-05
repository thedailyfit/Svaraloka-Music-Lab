"""
Svaraloka Music Lab — Conversational AI Meditation Advisor
RAG-powered chat agent that can:
  1. Recommend existing tracks from the library
  2. Generate music on demand (via music-generator service)
  3. Explain meditation techniques (breathing, body scan, mindfulness)
  4. Suggest personalized sessions with phases
  5. Provide frequency/brainwave education
"""

import os
import sys
import uuid
import json
import httpx
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "libs"))

from rag_utils import RAGPipeline
from embedding_utils.embeddings import generate_text_embedding
from frequency_tools import suggest_frequencies, BRAINWAVE_TABLE
from frequency_tools.frequencies import CHAKRA_FREQUENCIES, SOLFEGGIO_FREQUENCIES

# ─── Config ──────────────────────────────────────────────

QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-3.5-turbo")
MUSIC_GENERATOR_URL = os.environ.get("MUSIC_GENERATOR_URL", "http://music-generator:8001")

# ─── App ─────────────────────────────────────────────────

app = FastAPI(
    title="Svaraloka AI Meditation Advisor",
    description="Conversational AI for meditation music recommendations",
    version="2.0.0",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Session memory (in-memory; use Redis in production)
sessions: Dict[str, List[Dict[str, str]]] = {}
_chat_count = 0

_rag = None


def _get_rag():
    global _rag
    if _rag is None:
        try:
            from embedding_utils import QdrantManager
            qdrant = QdrantManager(url=QDRANT_URL)
        except Exception:
            qdrant = None
        _rag = RAGPipeline(
            qdrant_manager=qdrant,
            embedding_fn=generate_text_embedding,
            openai_api_key=OPENAI_API_KEY,
            llm_model=LLM_MODEL,
        )
    return _rag


# ─── Models ──────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., description="User message", min_length=1)
    session_id: Optional[str] = None


class SessionPhase(BaseModel):
    name: str
    duration: int  # seconds
    description: str
    type: str
    frequency: Optional[float] = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    tracks: List[Dict[str, Any]] = []
    suggested_frequencies: List[Dict[str, Any]] = []
    suggested_session: Optional[Dict[str, Any]] = None
    techniques: List[Dict[str, str]] = []
    can_generate: bool = False
    generation_prompt: str = ""


# ─── Meditation techniques knowledge base ────────────────

TECHNIQUES = {
    "breathing": {
        "name": "Breathing Meditation",
        "description": "Focus on your breath to calm the mind. Inhale for 4 counts, hold for 7, exhale for 8.",
        "best_for": "Anxiety, stress, beginners",
        "recommended_music": "ambient, healing",
        "recommended_brainwave": "alpha",
        "duration_min": 5,
    },
    "body_scan": {
        "name": "Body Scan Meditation",
        "description": "Progressively relax each body part from toes to head. Notice sensations without judgment.",
        "best_for": "Tension, insomnia, pain",
        "recommended_music": "healing, sleep",
        "recommended_brainwave": "theta",
        "duration_min": 15,
    },
    "mindfulness": {
        "name": "Mindfulness Meditation",
        "description": "Observe thoughts and sensations without attachment. Return attention to the present moment.",
        "best_for": "General well-being, focus, emotional regulation",
        "recommended_music": "meditation, ambient",
        "recommended_brainwave": "alpha",
        "duration_min": 10,
    },
    "loving_kindness": {
        "name": "Loving-Kindness (Metta)",
        "description": "Send love and compassion to yourself, loved ones, and all beings. Repeat: 'May you be happy, may you be safe.'",
        "best_for": "Compassion, relationships, self-esteem",
        "recommended_music": "healing, chakra",
        "recommended_brainwave": "alpha",
        "duration_min": 10,
    },
    "visualization": {
        "name": "Visualization Meditation",
        "description": "Create vivid mental imagery of peaceful places, golden light, or healing energy flowing through your body.",
        "best_for": "Creativity, goals, healing",
        "recommended_music": "ambient, nature",
        "recommended_brainwave": "theta",
        "duration_min": 15,
    },
    "mantra": {
        "name": "Mantra Meditation",
        "description": "Repeat a sacred word or phrase (like 'Om') silently or aloud. Let the vibration fill your awareness.",
        "best_for": "Focus, spiritual practice, anxiety",
        "recommended_music": "meditation, drone, chakra",
        "recommended_brainwave": "theta",
        "duration_min": 10,
    },
    "chakra": {
        "name": "Chakra Meditation",
        "description": "Focus on each of the 7 energy centers sequentially, visualizing their colors and associated qualities.",
        "best_for": "Energy balance, spiritual growth",
        "recommended_music": "chakra",
        "recommended_brainwave": "theta",
        "duration_min": 20,
    },
}


# ─── Intent detection ────────────────────────────────────

def _detect_intents(message: str) -> List[str]:
    """Detect what the user is asking for."""
    m = message.lower()
    intents = []
    if any(w in m for w in ["recommend", "suggest", "find", "need", "looking", "want"]):
        intents.append("recommend")
    if any(w in m for w in ["generate", "create", "make", "compose"]):
        intents.append("generate")
    if any(w in m for w in ["technique", "how to", "learn", "practice", "method"]):
        intents.append("technique")
    if any(w in m for w in ["session", "plan", "routine", "schedule", "journey"]):
        intents.append("session")
    if any(w in m for w in ["frequency", "hz", "brainwave", "binaural", "chakra", "solfeggio"]):
        intents.append("frequency")
    if any(w in m for w in ["explain", "what is", "tell me about", "describe"]):
        intents.append("explain")
    if not intents:
        intents.append("recommend")  # default
    return intents


def _detect_techniques(message: str) -> List[Dict[str, str]]:
    """Find relevant techniques from the message."""
    m = message.lower()
    found = []
    for key, tech in TECHNIQUES.items():
        if key in m or key.replace("_", " ") in m:
            found.append(tech)
    # If none matched, suggest based on keywords
    if not found:
        if any(w in m for w in ["anxiety", "stress", "nervous"]):
            found.append(TECHNIQUES["breathing"])
        elif any(w in m for w in ["sleep", "insomnia"]):
            found.append(TECHNIQUES["body_scan"])
        elif any(w in m for w in ["focus", "concentration"]):
            found.append(TECHNIQUES["mindfulness"])
    return found


def _build_session(message: str, duration_minutes: int = 30) -> Dict[str, Any]:
    """Build a personalized meditation session."""
    total = duration_minutes * 60
    techniques = _detect_techniques(message)
    technique = techniques[0] if techniques else TECHNIQUES["mindfulness"]

    phases = [
        {"name": "Settling In", "duration": int(total * 0.10), "description": "Find a comfortable position, close your eyes, take 3 deep breaths", "type": "intro", "frequency": None},
        {"name": "Breathwork", "duration": int(total * 0.15), "description": "4-7-8 breathing pattern to calm the nervous system", "type": "breathing", "frequency": None},
        {"name": "Deepening", "duration": int(total * 0.10), "description": "Binaural beats transition to deeper awareness", "type": "binaural", "frequency": 6.0},
        {"name": technique["name"], "duration": int(total * 0.45), "description": technique["description"], "type": "core", "frequency": None},
        {"name": "Integration", "duration": int(total * 0.15), "description": "Slowly return to awareness, gentle ambient sounds", "type": "ambient", "frequency": None},
        {"name": "Closing", "duration": int(total * 0.05), "description": "Three bells, gratitude moment", "type": "closing", "frequency": None},
    ]

    return {
        "title": f"Personalized {technique['name']} Session",
        "total_duration": total,
        "technique": technique["name"],
        "phases": phases,
        "recommended_brainwave": technique.get("recommended_brainwave", "alpha"),
    }


# ─── Endpoints ───────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "agent",
        "llm_available": bool(OPENAI_API_KEY),
        "active_sessions": len(sessions),
        "chats_total": _chat_count,
    }


@app.get("/metrics")
async def metrics():
    return {"service": "agent", "chats_total": _chat_count, "active_sessions": len(sessions)}


@app.get("/techniques")
async def list_techniques():
    """List all known meditation techniques."""
    return {"techniques": TECHNIQUES}


@app.get("/brainwaves")
async def list_brainwaves():
    """Brainwave frequency reference."""
    return BRAINWAVE_TABLE


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Conversational AI meditation advisor.

    Capabilities:
      - Recommend music from library (RAG search)
      - Generate custom music
      - Explain meditation techniques
      - Build personalized sessions
      - Suggest frequencies / brainwaves
    """
    global _chat_count
    _chat_count += 1

    session_id = request.session_id or str(uuid.uuid4())
    message = request.message

    # Session memory
    if session_id not in sessions:
        sessions[session_id] = []
    sessions[session_id].append({"role": "user", "content": message})

    # Detect intents
    intents = _detect_intents(message)

    # Gather context
    tracks = []
    freq_suggestions = []
    techniques = []
    suggested_session = None
    can_generate = False
    generation_prompt = ""

    # RAG search (always, for context)
    pipeline = _get_rag()
    rag_result = pipeline.query(user_query=message, limit=5)
    tracks = rag_result.get("tracks", [])
    response_text = rag_result.get("explanation", "")

    # Frequency suggestions
    if "frequency" in intents or "recommend" in intents:
        freq_suggestions = suggest_frequencies(message)

    # Technique explanations
    if "technique" in intents or "explain" in intents:
        techniques = _detect_techniques(message)
        if techniques:
            tech_text = "\n\n🧘 **Meditation Techniques:**\n"
            for t in techniques:
                tech_text += f"\n**{t['name']}**\n{t['description']}\n*Best for: {t['best_for']}*\n"
            response_text += tech_text

    # Session planning
    if "session" in intents:
        suggested_session = _build_session(message)
        session_text = f"\n\n📋 **Suggested Session:** {suggested_session['title']} ({suggested_session['total_duration'] // 60} min)\n"
        for p in suggested_session["phases"]:
            session_text += f"• {p['name']} ({p['duration'] // 60}:{p['duration'] % 60:02d})\n"
        response_text += session_text

    # Generation capability
    if "generate" in intents:
        can_generate = True
        generation_prompt = f"{message}, meditation instrumental, no vocals"
        response_text += f"\n\n✨ I can generate custom music for you! Use the prompt: *\"{generation_prompt}\"*"

    # Frequency info
    if freq_suggestions:
        freq_text = "\n\n🎵 **Suggested Frequencies:**\n"
        for s in freq_suggestions[:3]:
            freq_text += f"• **{s.get('name', s.get('key', ''))}** ({s.get('frequency', '')} Hz) — {s.get('purpose', '')}\n"
        response_text += freq_text

    # Store response
    sessions[session_id].append({"role": "assistant", "content": response_text})

    return ChatResponse(
        session_id=session_id,
        response=response_text,
        tracks=tracks[:5],
        suggested_frequencies=[
            {"name": s.get("name", s.get("key", "")), "frequency": s.get("frequency", 0), "purpose": s.get("purpose", "")}
            for s in freq_suggestions[:5]
        ],
        suggested_session=suggested_session,
        techniques=[
            {"name": t["name"], "description": t["description"], "best_for": t["best_for"]}
            for t in techniques
        ],
        can_generate=can_generate,
        generation_prompt=generation_prompt,
    )


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get chat history for a session."""
    return {
        "session_id": session_id,
        "messages": sessions.get(session_id, []),
        "message_count": len(sessions.get(session_id, [])),
    }


@app.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """Clear a chat session."""
    sessions.pop(session_id, None)
    return {"status": "cleared", "session_id": session_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
