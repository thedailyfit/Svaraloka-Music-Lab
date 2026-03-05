"""
Svaraloka — AI Engine 7: Personalization Engine + Analytics

Tracks user preferences, behavior, mood, and session data.
Feeds the recommendation AI with user-specific signals.

Database tables:
  - users: User profiles
  - user_events: Every action (play, skip, like, generate, search)
  - user_preferences: Learned style/frequency/duration preferences
  - mood_logs: Before/after meditation mood tracking
"""

import os
import uuid
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

try:
    import databases
except ImportError:
    databases = None


DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://svaraloka:svaraloka_secret@localhost:5432/svaraloka",
)


# ─── SQL Schema ──────────────────────────────────────────

PERSONALIZATION_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(100) UNIQUE,
    display_name VARCHAR(200),
    created_at TIMESTAMP DEFAULT NOW(),
    last_active TIMESTAMP DEFAULT NOW(),
    total_listen_minutes FLOAT DEFAULT 0,
    session_count INTEGER DEFAULT 0,
    favorite_style VARCHAR(100),
    favorite_frequency FLOAT,
    preferred_duration INTEGER DEFAULT 600
);

CREATE TABLE IF NOT EXISTS user_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    event_type VARCHAR(50) NOT NULL,
    track_id UUID,
    session_id UUID,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_events_user ON user_events(user_id);
CREATE INDEX IF NOT EXISTS idx_events_type ON user_events(event_type);
CREATE INDEX IF NOT EXISTS idx_events_track ON user_events(track_id);

CREATE TABLE IF NOT EXISTS user_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE REFERENCES users(id),
    preferred_styles TEXT[] DEFAULT '{}',
    preferred_frequencies FLOAT[] DEFAULT '{}',
    preferred_instruments TEXT[] DEFAULT '{}',
    preferred_moods TEXT[] DEFAULT '{}',
    avg_session_duration INTEGER DEFAULT 600,
    preferred_time_of_day VARCHAR(20) DEFAULT 'any',
    energy_preference FLOAT DEFAULT 0.3,
    calmness_preference FLOAT DEFAULT 0.7,
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mood_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    session_id UUID,
    mood_before VARCHAR(50),
    mood_after VARCHAR(50),
    stress_before INTEGER CHECK (stress_before BETWEEN 1 AND 10),
    stress_after INTEGER CHECK (stress_after BETWEEN 1 AND 10),
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
"""

# ─── Event Types ─────────────────────────────────────────

EVENT_TYPES = [
    "play",          # Started playing a track
    "complete",      # Finished listening to a track
    "skip",          # Skipped a track
    "like",          # Liked/favorited a track
    "unlike",        # Removed like
    "search",        # Searched for music
    "generate",      # Generated music
    "download",      # Downloaded a track
    "session_start", # Started a meditation session
    "session_end",   # Completed a meditation session
    "mood_log",      # Logged mood
    "recommend",     # Received recommendations
]


class PersonalizationEngine:
    """
    Tracks user behavior and learns preferences over time.
    Powers the context-aware recommendation system.
    """

    def __init__(self, db=None):
        self.db = db

    async def init_schema(self):
        """Create personalization tables."""
        if self.db is None:
            return
        for stmt in PERSONALIZATION_SCHEMA.strip().split(";"):
            stmt = stmt.strip()
            if stmt:
                try:
                    await self.db.execute(stmt)
                except Exception:
                    pass

    # ─── User Management ─────────────────────────────────

    async def get_or_create_user(self, user_id: str = None, username: str = None) -> Dict[str, Any]:
        """Get existing user or create a new one."""
        if user_id:
            row = await self.db.fetch_one("SELECT * FROM users WHERE id = :id", {"id": user_id})
            if row:
                return dict(row)

        uid = user_id or str(uuid.uuid4())
        uname = username or f"user_{uid[:8]}"
        await self.db.execute(
            "INSERT INTO users (id, username, display_name) VALUES (:id, :username, :name) ON CONFLICT DO NOTHING",
            {"id": uid, "username": uname, "name": uname},
        )
        return {"id": uid, "username": uname}

    # ─── Event Tracking ──────────────────────────────────

    async def track_event(
        self,
        user_id: str,
        event_type: str,
        track_id: str = None,
        session_id: str = None,
        metadata: Dict[str, Any] = None,
    ):
        """Log a user action event."""
        await self.db.execute(
            """INSERT INTO user_events (user_id, event_type, track_id, session_id, metadata)
               VALUES (:uid, :evt, :tid, :sid, :meta)""",
            {
                "uid": user_id,
                "evt": event_type,
                "tid": track_id,
                "sid": session_id,
                "meta": json.dumps(metadata or {}),
            },
        )
        # Update last_active
        await self.db.execute(
            "UPDATE users SET last_active = NOW() WHERE id = :id",
            {"id": user_id},
        )

    # ─── Preference Learning ─────────────────────────────

    async def learn_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Analyze user event history and compute learned preferences.
        This runs periodically to update the preference model.
        """
        # Get played tracks
        played = await self.db.fetch_all(
            """SELECT t.category, t.mood_tags, t.dominant_frequency, t.bpm, t.duration
               FROM user_events e
               JOIN tracks t ON t.id = e.track_id
               WHERE e.user_id = :uid AND e.event_type IN ('play', 'complete', 'like')
               ORDER BY e.created_at DESC LIMIT 100""",
            {"uid": user_id},
        )

        if not played:
            return {}

        # Aggregate preferences
        styles = {}
        frequencies = []
        moods = {}
        durations = []

        for row in played:
            cat = row["category"]
            styles[cat] = styles.get(cat, 0) + 1

            if row["dominant_frequency"]:
                frequencies.append(row["dominant_frequency"])

            for mood in (row["mood_tags"] or []):
                moods[mood] = moods.get(mood, 0) + 1

            if row["duration"]:
                durations.append(row["duration"])

        top_styles = sorted(styles, key=styles.get, reverse=True)[:5]
        top_moods = sorted(moods, key=moods.get, reverse=True)[:5]
        avg_freq = sum(frequencies) / len(frequencies) if frequencies else 0
        avg_dur = int(sum(durations) / len(durations)) if durations else 600

        # Upsert preferences
        await self.db.execute(
            """INSERT INTO user_preferences (user_id, preferred_styles, preferred_moods,
                   avg_session_duration, updated_at)
               VALUES (:uid, :styles, :moods, :dur, NOW())
               ON CONFLICT (user_id) DO UPDATE SET
                   preferred_styles = :styles,
                   preferred_moods = :moods,
                   avg_session_duration = :dur,
                   updated_at = NOW()""",
            {"uid": user_id, "styles": top_styles, "moods": top_moods, "dur": avg_dur},
        )

        return {
            "preferred_styles": top_styles,
            "preferred_moods": top_moods,
            "avg_frequency": avg_freq,
            "avg_duration": avg_dur,
        }

    async def get_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user's current learned preferences."""
        row = await self.db.fetch_one(
            "SELECT * FROM user_preferences WHERE user_id = :uid",
            {"uid": user_id},
        )
        if row:
            return dict(row)
        return {}

    # ─── Mood Tracking ───────────────────────────────────

    async def log_mood(
        self,
        user_id: str,
        mood_before: str,
        mood_after: str = None,
        stress_before: int = 5,
        stress_after: int = None,
        session_id: str = None,
    ):
        """Log mood before and after meditation."""
        await self.db.execute(
            """INSERT INTO mood_logs (user_id, session_id, mood_before, mood_after,
                   stress_before, stress_after)
               VALUES (:uid, :sid, :mb, :ma, :sb, :sa)""",
            {
                "uid": user_id, "sid": session_id,
                "mb": mood_before, "ma": mood_after,
                "sb": stress_before, "sa": stress_after,
            },
        )

    async def get_mood_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get user's mood log history."""
        rows = await self.db.fetch_all(
            "SELECT * FROM mood_logs WHERE user_id = :uid ORDER BY created_at DESC LIMIT :lim",
            {"uid": user_id, "lim": limit},
        )
        return [dict(r) for r in rows]

    # ─── Analytics Queries ────────────────────────────────

    async def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive user analytics."""
        total_plays = await self.db.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE user_id = :uid AND event_type = 'play'",
            {"uid": user_id},
        )
        total_likes = await self.db.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE user_id = :uid AND event_type = 'like'",
            {"uid": user_id},
        )
        total_sessions = await self.db.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE user_id = :uid AND event_type = 'session_start'",
            {"uid": user_id},
        )
        total_generates = await self.db.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE user_id = :uid AND event_type = 'generate'",
            {"uid": user_id},
        )

        # Most played tracks
        top_tracks = await self.db.fetch_all(
            """SELECT t.title, t.id, COUNT(*) as play_count
               FROM user_events e JOIN tracks t ON t.id = e.track_id
               WHERE e.user_id = :uid AND e.event_type = 'play'
               GROUP BY t.id, t.title ORDER BY play_count DESC LIMIT 5""",
            {"uid": user_id},
        )

        # Average mood improvement
        mood_improvement = await self.db.fetch_one(
            """SELECT AVG(stress_before - stress_after) as avg_stress_reduction,
                      COUNT(*) as mood_entries
               FROM mood_logs WHERE user_id = :uid AND stress_after IS NOT NULL""",
            {"uid": user_id},
        )

        return {
            "total_plays": total_plays or 0,
            "total_likes": total_likes or 0,
            "total_sessions": total_sessions or 0,
            "total_generates": total_generates or 0,
            "top_tracks": [dict(r) for r in (top_tracks or [])],
            "avg_stress_reduction": float(mood_improvement["avg_stress_reduction"] or 0) if mood_improvement else 0,
            "mood_entries": int(mood_improvement["mood_entries"] or 0) if mood_improvement else 0,
        }


class AnalyticsEngine:
    """
    Platform-wide analytics: popular tracks, peak hours, mood trends.
    """

    def __init__(self, db=None):
        self.db = db

    async def get_platform_stats(self) -> Dict[str, Any]:
        """Get overall platform statistics."""
        total_users = await self.db.fetch_val("SELECT COUNT(*) FROM users") or 0
        total_tracks = await self.db.fetch_val("SELECT COUNT(*) FROM tracks") or 0
        total_events = await self.db.fetch_val("SELECT COUNT(*) FROM user_events") or 0
        total_sessions = await self.db.fetch_val(
            "SELECT COUNT(*) FROM user_events WHERE event_type = 'session_start'"
        ) or 0

        return {
            "total_users": total_users,
            "total_tracks": total_tracks,
            "total_events": total_events,
            "total_sessions": total_sessions,
        }

    async def get_popular_tracks(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most played tracks across all users."""
        rows = await self.db.fetch_all(
            """SELECT t.id, t.title, t.category, COUNT(*) as play_count
               FROM user_events e JOIN tracks t ON t.id = e.track_id
               WHERE e.event_type = 'play'
               GROUP BY t.id, t.title, t.category ORDER BY play_count DESC LIMIT :lim""",
            {"lim": limit},
        )
        return [dict(r) for r in (rows or [])]

    async def get_mood_trends(self, days: int = 30) -> Dict[str, Any]:
        """Aggregate mood data across all users."""
        rows = await self.db.fetch_all(
            """SELECT mood_before, mood_after,
                      AVG(stress_before) as avg_stress_before,
                      AVG(stress_after) as avg_stress_after,
                      COUNT(*) as count
               FROM mood_logs
               WHERE created_at > NOW() - INTERVAL ':d days'
               GROUP BY mood_before, mood_after
               ORDER BY count DESC LIMIT 20""",
            {"d": days},
        )
        return {
            "mood_transitions": [dict(r) for r in (rows or [])],
            "period_days": days,
        }

    async def get_hourly_activity(self) -> List[Dict[str, Any]]:
        """Get activity distribution by hour of day."""
        rows = await self.db.fetch_all(
            """SELECT EXTRACT(HOUR FROM created_at) as hour, COUNT(*) as events
               FROM user_events GROUP BY hour ORDER BY hour"""
        )
        return [dict(r) for r in (rows or [])]

    async def get_category_distribution(self) -> Dict[str, int]:
        """Track category popularity."""
        rows = await self.db.fetch_all(
            "SELECT category, COUNT(*) as count FROM tracks GROUP BY category ORDER BY count DESC"
        )
        return {r["category"]: r["count"] for r in (rows or [])}
