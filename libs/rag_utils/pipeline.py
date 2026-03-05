"""
RAG (Retrieval-Augmented Generation) Pipeline for meditation music.

Flow: Query → Embed → Vector Search → Context Build → LLM Generate
"""

import os
import json
from typing import Dict, Any, List, Optional

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


SYSTEM_PROMPT = """You are Svaraloka, an expert AI meditation music advisor.
You help users find and create the perfect meditation music experience.

Your expertise covers:
- Meditation music genres (ambient, drone, healing frequencies, nature sounds)
- Binaural beats and brainwave entrainment (Delta, Theta, Alpha, Beta, Gamma)
- Chakra frequencies and healing tones
- Music for specific mental states (focus, sleep, relaxation, anxiety relief)
- Meditation session structure and timing

When recommending music, explain WHY each track fits the user's needs.
Reference specific audio features (BPM, frequency, mood) when relevant.
Always be warm, knowledgeable, and supportive.

IMPORTANT: You only work with instrumental music. No vocals or lyrics.
"""


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline for music recommendations.

    Steps:
    1. Convert user query to embedding
    2. Search vector database for relevant tracks
    3. Build context from retrieved metadata
    4. Generate LLM response with context
    """

    def __init__(
        self,
        qdrant_manager=None,
        embedding_fn=None,
        openai_api_key: Optional[str] = None,
        llm_model: str = "gpt-3.5-turbo",
    ):
        self.qdrant = qdrant_manager
        self.embedding_fn = embedding_fn
        self.llm_model = llm_model

        api_key = openai_api_key or os.environ.get("OPENAI_API_KEY")
        if OpenAI and api_key:
            self.llm_client = OpenAI(api_key=api_key)
        else:
            self.llm_client = None

    def query(
        self,
        user_query: str,
        limit: int = 5,
        tags_filter: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Run the full RAG pipeline.

        Args:
            user_query: Natural language query.
            limit: Max tracks to retrieve.
            tags_filter: Optional tag filter.

        Returns:
            Dictionary with recommended tracks and explanation.
        """
        # Step 1: Generate query embedding
        query_embedding = self._embed_query(user_query)

        # Step 2: Vector search
        retrieved_tracks = self._search(query_embedding, limit, tags_filter)

        # Step 3: Build context
        context = self._build_context(retrieved_tracks)

        # Step 4: Generate LLM response
        response = self._generate_response(user_query, context, retrieved_tracks)

        return {
            "query": user_query,
            "tracks": retrieved_tracks,
            "explanation": response,
            "can_generate": True,
        }

    def _embed_query(self, query: str) -> list:
        """Convert query to embedding vector."""
        if self.embedding_fn:
            return self.embedding_fn(query).tolist()
        # Fallback: return empty embedding
        return [0.0] * 128

    def _search(
        self,
        embedding: list,
        limit: int,
        tags_filter: Optional[List[str]],
    ) -> List[Dict[str, Any]]:
        """Search vector database."""
        if self.qdrant:
            return self.qdrant.search(embedding, limit, tags_filter)
        return []

    def _build_context(self, tracks: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved tracks."""
        if not tracks:
            return "No relevant tracks found in the library."

        lines = ["Available meditation music tracks:\n"]
        for i, track in enumerate(tracks, 1):
            lines.append(f"{i}. **{track.get('title', 'Untitled')}**")
            lines.append(f"   - Tags: {', '.join(track.get('tags', []) + track.get('mood_tags', []))}")
            lines.append(f"   - BPM: {track.get('bpm', 'N/A')}")
            lines.append(f"   - Duration: {track.get('duration', 0):.0f}s")
            lines.append(f"   - Relevance: {track.get('score', 0):.2f}")
            lines.append("")

        return "\n".join(lines)

    def _generate_response(
        self,
        query: str,
        context: str,
        tracks: List[Dict[str, Any]],
    ) -> str:
        """Generate LLM response with context."""
        if self.llm_client:
            try:
                messages = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": f"User request: {query}\n\n"
                        f"Retrieved music context:\n{context}\n\n"
                        f"Based on the available tracks and the user's needs, "
                        f"provide personalized recommendations with explanations. "
                        f"If no perfect match exists, suggest generating new music.",
                    },
                ]

                response = self.llm_client.chat.completions.create(
                    model=self.llm_model,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=500,
                )

                return response.choices[0].message.content
            except Exception as e:
                return self._fallback_response(query, tracks)
        else:
            return self._fallback_response(query, tracks)

    def _fallback_response(
        self,
        query: str,
        tracks: List[Dict[str, Any]],
    ) -> str:
        """Generate a simple response without LLM."""
        if tracks:
            track_list = "\n".join(
                f"  • {t.get('title', 'Untitled')} "
                f"(mood: {', '.join(t.get('mood_tags', ['unknown']))})"
                for t in tracks[:3]
            )
            return (
                f"Based on your request for '{query}', "
                f"here are the most relevant tracks from our library:\n\n"
                f"{track_list}\n\n"
                f"These tracks were selected based on their audio features "
                f"and mood characteristics. You can also generate custom music "
                f"using the Music Generator with a prompt based on your needs. "
                f"(Note: For richer recommendations, configure an OpenAI API key.)"
            )
        else:
            return (
                f"No matching tracks found for '{query}'. "
                f"You can generate custom meditation music using the Music Generator. "
                f"Try a prompt like: '{query} meditation music' "
                f"(Note: For AI-powered recommendations, configure an OpenAI API key.)"
            )
