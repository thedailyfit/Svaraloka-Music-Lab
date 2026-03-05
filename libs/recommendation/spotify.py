"""
Svaraloka — AI Engine 3: Spotify-Level Recommendation System

Three-layer hybrid recommendation:
  1. Collaborative Filtering — "users who liked this also liked..."
  2. Content-Based Filtering — audio feature similarity
  3. Context-Aware Filtering — time of day, mood, goal, duration

Combines all three with weighted scoring for final recommendations.
"""

import os
import math
import numpy as np
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple


class CollaborativeFilter:
    """
    User-user collaborative filtering.
    "Users who listened to track A also listened to tracks B, C, D."
    """

    def __init__(self, db=None):
        self.db = db

    async def get_similar_users(self, user_id: str, limit: int = 10) -> List[str]:
        """Find users with similar listening patterns."""
        if self.db is None:
            return []

        # Get tracks this user has played/liked
        user_tracks = await self.db.fetch_all(
            """SELECT DISTINCT track_id FROM user_events
               WHERE user_id = :uid AND event_type IN ('play', 'complete', 'like')
               AND track_id IS NOT NULL""",
            {"uid": user_id},
        )
        user_track_ids = {str(r["track_id"]) for r in user_tracks}

        if not user_track_ids:
            return []

        # Find users who played the same tracks (Jaccard similarity)
        similar = await self.db.fetch_all(
            """SELECT e.user_id, COUNT(DISTINCT e.track_id) as overlap
               FROM user_events e
               WHERE e.user_id != :uid
                 AND e.event_type IN ('play', 'complete', 'like')
                 AND e.track_id = ANY(:tids)
               GROUP BY e.user_id
               ORDER BY overlap DESC
               LIMIT :lim""",
            {"uid": user_id, "tids": list(user_track_ids), "lim": limit},
        )
        return [str(r["user_id"]) for r in similar]

    async def recommend(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get collaborative filtering recommendations."""
        similar_users = await self.get_similar_users(user_id)
        if not similar_users:
            return []

        # Get tracks similar users liked that this user hasn't heard
        recs = await self.db.fetch_all(
            """SELECT t.id, t.title, t.category, t.mood_tags, t.duration,
                      COUNT(DISTINCT e.user_id) as user_count,
                      SUM(CASE WHEN e.event_type = 'like' THEN 2 ELSE 1 END) as score
               FROM user_events e
               JOIN tracks t ON t.id = e.track_id
               WHERE e.user_id = ANY(:sids)
                 AND e.event_type IN ('play', 'complete', 'like')
                 AND e.track_id NOT IN (
                     SELECT track_id FROM user_events
                     WHERE user_id = :uid AND track_id IS NOT NULL
                 )
               GROUP BY t.id, t.title, t.category, t.mood_tags, t.duration
               ORDER BY score DESC
               LIMIT :lim""",
            {"sids": similar_users, "uid": user_id, "lim": limit},
        )

        return [
            {
                "track_id": str(r["id"]),
                "title": r["title"],
                "category": r["category"],
                "mood_tags": r["mood_tags"] or [],
                "score": float(r["score"]),
                "reason": f"Popular among {r['user_count']} users with similar taste",
                "method": "collaborative",
            }
            for r in recs
        ]


class ContentBasedFilter:
    """
    Content-based filtering using audio feature similarity.
    Matches tracks by spectral features, energy, tempo, key, etc.
    """

    # Feature weights for meditation music similarity
    FEATURE_WEIGHTS = {
        "energy_score": 2.0,
        "calmness_score": 2.5,
        "bpm": 1.0,
        "spectral_centroid": 1.5,
        "harmonic_ratio": 1.5,
        "dominant_frequency": 1.0,
    }

    def __init__(self, db=None, qdrant=None):
        self.db = db
        self.qdrant = qdrant

    async def recommend_by_track(self, track_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Find similar tracks to a given track using audio features."""
        # Get the source track's features
        source = await self.db.fetch_one(
            "SELECT * FROM tracks WHERE id = :id", {"id": track_id}
        )
        if not source:
            return []

        return await self._find_similar(dict(source), limit, exclude_ids=[track_id])

    async def recommend_by_profile(
        self,
        preferred_styles: List[str],
        preferred_moods: List[str],
        energy_pref: float = 0.3,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Recommend based on user's learned preference profile."""
        query_parts = []
        params: Dict[str, Any] = {"lim": limit}

        if preferred_styles:
            query_parts.append("category = ANY(:styles)")
            params["styles"] = preferred_styles
        if preferred_moods:
            query_parts.append("mood_tags && :moods")
            params["moods"] = preferred_moods

        where = " AND ".join(query_parts) if query_parts else "1=1"

        rows = await self.db.fetch_all(
            f"""SELECT id, title, category, mood_tags, duration,
                       rms_energy, dominant_frequency, bpm
                FROM tracks WHERE {where}
                ORDER BY ABS(rms_energy - :energy) ASC
                LIMIT :lim""",
            {**params, "energy": energy_pref},
        )

        return [
            {
                "track_id": str(r["id"]),
                "title": r["title"],
                "category": r["category"],
                "mood_tags": r["mood_tags"] or [],
                "score": 1.0 - abs(float(r["rms_energy"] or 0) - energy_pref),
                "reason": f"Matches your preference for {r['category']} music",
                "method": "content",
            }
            for r in rows
        ]

    async def _find_similar(
        self, source: Dict, limit: int, exclude_ids: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Feature-space similarity search."""
        all_tracks = await self.db.fetch_all(
            "SELECT * FROM tracks WHERE id != :src LIMIT 200",
            {"src": source.get("id", "")},
        )

        scored = []
        for row in all_tracks:
            track = dict(row)
            sim = self._compute_similarity(source, track)
            scored.append((track, sim))

        scored.sort(key=lambda x: x[1], reverse=True)
        results = []
        for track, sim in scored[:limit]:
            if exclude_ids and str(track["id"]) in exclude_ids:
                continue
            results.append({
                "track_id": str(track["id"]),
                "title": track["title"],
                "category": track["category"],
                "score": round(sim, 3),
                "reason": f"Similar audio features (score: {sim:.2f})",
                "method": "content",
            })

        return results

    def _compute_similarity(self, a: Dict, b: Dict) -> float:
        """Compute weighted feature similarity between two tracks."""
        total_weight = 0.0
        similarity = 0.0

        for feature, weight in self.FEATURE_WEIGHTS.items():
            va = a.get(feature)
            vb = b.get(feature)
            if va is not None and vb is not None:
                try:
                    va, vb = float(va), float(vb)
                    max_val = max(abs(va), abs(vb), 1.0)
                    feat_sim = 1.0 - abs(va - vb) / max_val
                    similarity += weight * feat_sim
                    total_weight += weight
                except (ValueError, TypeError):
                    pass

        # Category match bonus
        if a.get("category") == b.get("category"):
            similarity += 1.0
            total_weight += 1.0

        # Mood overlap bonus
        a_moods = set(a.get("mood_tags") or [])
        b_moods = set(b.get("mood_tags") or [])
        if a_moods and b_moods:
            overlap = len(a_moods & b_moods) / max(len(a_moods | b_moods), 1)
            similarity += 1.5 * overlap
            total_weight += 1.5

        return similarity / total_weight if total_weight > 0 else 0.0


class ContextAwareFilter:
    """
    Context-aware filtering based on:
      - Time of day (morning/afternoon/evening/night)
      - User mood
      - Meditation goal
      - Session duration
    """

    # Context-to-music mapping
    TIME_PROFILES = {
        "morning": {"styles": ["ambient", "nature_ambience", "motivational"], "energy_range": (0.3, 0.6), "moods": ["uplifting", "peaceful", "focused"]},
        "afternoon": {"styles": ["ambient", "focus", "motivational"], "energy_range": (0.3, 0.5), "moods": ["focused", "energizing"]},
        "evening": {"styles": ["meditation", "healing", "ambient"], "energy_range": (0.1, 0.4), "moods": ["peaceful", "meditative", "healing"]},
        "night": {"styles": ["sleep", "meditation", "drone", "healing"], "energy_range": (0.0, 0.3), "moods": ["meditative", "peaceful"]},
    }

    GOAL_PROFILES = {
        "sleep": {"styles": ["sleep", "drone", "healing"], "energy_max": 0.2, "bpm_max": 65, "brainwave": "delta"},
        "meditation": {"styles": ["meditation", "healing", "chakra"], "energy_max": 0.3, "bpm_max": 80, "brainwave": "theta"},
        "relaxation": {"styles": ["ambient", "nature_ambience", "meditation"], "energy_max": 0.4, "bpm_max": 90, "brainwave": "alpha"},
        "focus": {"styles": ["ambient", "focus", "drone"], "energy_range": (0.2, 0.5), "bpm_range": (60, 100), "brainwave": "beta"},
        "healing": {"styles": ["healing", "chakra", "meditation"], "energy_max": 0.35, "brainwave": "theta"},
        "anxiety": {"styles": ["ambient", "nature_ambience", "healing"], "energy_max": 0.3, "bpm_max": 75, "brainwave": "alpha"},
        "creativity": {"styles": ["ambient", "nature_ambience"], "energy_range": (0.2, 0.45), "brainwave": "theta"},
    }

    MOOD_TO_STYLES = {
        "anxious": ["ambient", "nature_ambience", "healing"],
        "sad": ["healing", "meditation", "ambient"],
        "stressed": ["meditation", "nature_ambience"],
        "tired": ["motivational", "focus"],
        "peaceful": ["meditation", "ambient", "drone"],
        "energetic": ["motivational", "focus"],
    }

    def __init__(self, db=None):
        self.db = db

    def get_time_of_day(self) -> str:
        """Determine current time context."""
        hour = datetime.now().hour
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"

    async def recommend(
        self,
        user_mood: str = None,
        goal: str = None,
        duration: int = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Context-aware recommendations."""
        time_of_day = self.get_time_of_day()
        time_profile = self.TIME_PROFILES.get(time_of_day, self.TIME_PROFILES["evening"])

        # Build target styles
        target_styles = set(time_profile["styles"])
        target_moods = set(time_profile.get("moods", []))
        energy_range = time_profile.get("energy_range", (0.0, 1.0))

        # Overlay goal
        if goal and goal in self.GOAL_PROFILES:
            gp = self.GOAL_PROFILES[goal]
            target_styles = target_styles & set(gp.get("styles", target_styles)) or set(gp["styles"])
            if "energy_max" in gp:
                energy_range = (0.0, gp["energy_max"])
            if "energy_range" in gp:
                energy_range = gp["energy_range"]

        # Overlay mood
        if user_mood and user_mood in self.MOOD_TO_STYLES:
            mood_styles = set(self.MOOD_TO_STYLES[user_mood])
            target_styles = target_styles & mood_styles or mood_styles

        # Query database
        rows = await self.db.fetch_all(
            """SELECT id, title, category, mood_tags, duration, rms_energy, bpm
               FROM tracks
               WHERE category = ANY(:styles)
                 AND rms_energy BETWEEN :emin AND :emax
               ORDER BY RANDOM()
               LIMIT :lim""",
            {
                "styles": list(target_styles),
                "emin": energy_range[0],
                "emax": energy_range[1],
                "lim": limit,
            },
        )

        context_desc = f"{time_of_day}"
        if goal:
            context_desc += f", goal={goal}"
        if user_mood:
            context_desc += f", mood={user_mood}"

        return [
            {
                "track_id": str(r["id"]),
                "title": r["title"],
                "category": r["category"],
                "mood_tags": r["mood_tags"] or [],
                "score": 0.8,
                "reason": f"Recommended for {context_desc}",
                "method": "context",
            }
            for r in rows
        ]


class SpotifyRecommender:
    """
    Hybrid recommendation engine combining all three systems.

    Final score = w1 * collaborative + w2 * content + w3 * context

    Weights adapt based on available data:
      - New users: heavy on content + context (cold start)
      - Active users: heavy on collaborative
    """

    def __init__(self, db=None, qdrant=None):
        self.db = db
        self.collaborative = CollaborativeFilter(db)
        self.content = ContentBasedFilter(db, qdrant)
        self.context = ContextAwareFilter(db)

    async def recommend(
        self,
        user_id: str = None,
        query: str = None,
        mood: str = None,
        goal: str = None,
        duration: int = None,
        limit: int = 10,
    ) -> Dict[str, Any]:
        """
        Get hybrid recommendations combining all three systems.

        Returns merged, deduplicated, scored results.
        """
        all_recs: List[Dict[str, Any]] = []
        methods_used = []

        # Determine weights based on user activity
        user_events_count = 0
        if user_id and self.db:
            user_events_count = await self.db.fetch_val(
                "SELECT COUNT(*) FROM user_events WHERE user_id = :uid",
                {"uid": user_id},
            ) or 0

        # Weight: more history → more collaborative weight
        if user_events_count > 20:
            w_collab, w_content, w_context = 0.45, 0.30, 0.25
        elif user_events_count > 5:
            w_collab, w_content, w_context = 0.25, 0.40, 0.35
        else:
            # Cold start: rely on content + context
            w_collab, w_content, w_context = 0.05, 0.50, 0.45

        # 1. Collaborative filtering
        if user_id and user_events_count > 3:
            try:
                collab_recs = await self.collaborative.recommend(user_id, limit)
                for r in collab_recs:
                    r["score"] = r["score"] * w_collab
                all_recs.extend(collab_recs)
                methods_used.append("collaborative")
            except Exception:
                pass

        # 2. Content-based filtering
        if user_id and self.db:
            try:
                prefs = await self.db.fetch_one(
                    "SELECT * FROM user_preferences WHERE user_id = :uid",
                    {"uid": user_id},
                )
                if prefs:
                    content_recs = await self.content.recommend_by_profile(
                        preferred_styles=prefs["preferred_styles"] or [],
                        preferred_moods=prefs["preferred_moods"] or [],
                        energy_pref=float(prefs.get("energy_preference", 0.3) or 0.3),
                        limit=limit,
                    )
                    for r in content_recs:
                        r["score"] = r["score"] * w_content
                    all_recs.extend(content_recs)
                    methods_used.append("content")
            except Exception:
                pass

        # 3. Context-aware filtering
        try:
            context_recs = await self.context.recommend(
                user_mood=mood, goal=goal, duration=duration, limit=limit
            )
            for r in context_recs:
                r["score"] = r["score"] * w_context
            all_recs.extend(context_recs)
            methods_used.append("context")
        except Exception:
            pass

        # Merge and deduplicate
        merged = self._merge_recommendations(all_recs)

        # Sort by final score
        merged.sort(key=lambda x: x["score"], reverse=True)

        return {
            "tracks": merged[:limit],
            "methods_used": methods_used,
            "weights": {"collaborative": w_collab, "content": w_content, "context": w_context},
            "user_events_count": user_events_count,
            "cold_start": user_events_count < 5,
            "time_of_day": self.context.get_time_of_day(),
        }

    def _merge_recommendations(self, recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge duplicate tracks, combining scores and reasons."""
        by_id: Dict[str, Dict] = {}
        for r in recs:
            tid = r["track_id"]
            if tid in by_id:
                by_id[tid]["score"] += r["score"]
                if r["method"] not in by_id[tid]["methods"]:
                    by_id[tid]["methods"].append(r["method"])
                    by_id[tid]["reasons"].append(r["reason"])
            else:
                by_id[tid] = {
                    **r,
                    "methods": [r["method"]],
                    "reasons": [r["reason"]],
                }
        return list(by_id.values())
