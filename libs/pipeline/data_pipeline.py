"""
Svaraloka — Data Pipeline (Lightweight Kafka Alternative)

Uses Redis Streams for event streaming, feature store, and pipeline orchestration.
This provides the same event-driven architecture as Kafka/Spark at a
development-friendly scale.

Components:
  - EventBus: Redis Streams-based event publishing/subscribing
  - FeatureStore: Precomputed audio + user features
  - PipelineOrchestrator: Coordinates async processing jobs
"""

import os
import json
import time
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable

try:
    import redis
except ImportError:
    redis = None


REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")


class EventBus:
    """
    Redis Streams-based event bus.
    Replaces Kafka for local development with the same publish/subscribe pattern.

    Streams:
      - svaraloka:events:user    — user actions (play, like, generate, etc.)
      - svaraloka:events:system  — system events (analysis complete, generation done)
      - svaraloka:events:metrics — analytics data points
    """

    STREAMS = {
        "user": "svaraloka:events:user",
        "system": "svaraloka:events:system",
        "metrics": "svaraloka:events:metrics",
    }

    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or REDIS_URL
        self._client = None

    @property
    def client(self):
        if self._client is None and redis:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
        return self._client

    def publish(self, stream: str, event_type: str, data: Dict[str, Any]) -> str:
        """Publish an event to a stream. Returns the event ID."""
        if not self.client:
            return ""

        stream_key = self.STREAMS.get(stream, f"svaraloka:events:{stream}")
        event = {
            "event_type": event_type,
            "data": json.dumps(data),
            "timestamp": datetime.utcnow().isoformat(),
            "event_id": str(uuid.uuid4())[:8],
        }
        msg_id = self.client.xadd(stream_key, event, maxlen=10000)
        return str(msg_id)

    def consume(self, stream: str, count: int = 10, block: int = 0) -> List[Dict[str, Any]]:
        """Read events from a stream."""
        if not self.client:
            return []

        stream_key = self.STREAMS.get(stream, f"svaraloka:events:{stream}")
        messages = self.client.xread({stream_key: "0-0"}, count=count, block=block)

        events = []
        for _, entries in messages:
            for msg_id, fields in entries:
                event = dict(fields)
                event["_id"] = msg_id
                if "data" in event:
                    try:
                        event["data"] = json.loads(event["data"])
                    except json.JSONDecodeError:
                        pass
                events.append(event)

        return events

    def consume_new(self, stream: str, last_id: str = "$", count: int = 10, block: int = 1000) -> tuple:
        """Read only new events since last_id. Returns (events, new_last_id)."""
        if not self.client:
            return [], last_id

        stream_key = self.STREAMS.get(stream, f"svaraloka:events:{stream}")
        messages = self.client.xread({stream_key: last_id}, count=count, block=block)

        events = []
        new_last_id = last_id
        for _, entries in messages:
            for msg_id, fields in entries:
                event = dict(fields)
                event["_id"] = msg_id
                if "data" in event:
                    try:
                        event["data"] = json.loads(event["data"])
                    except json.JSONDecodeError:
                        pass
                events.append(event)
                new_last_id = msg_id

        return events, new_last_id

    def stream_length(self, stream: str) -> int:
        """Get the number of events in a stream."""
        if not self.client:
            return 0
        stream_key = self.STREAMS.get(stream, f"svaraloka:events:{stream}")
        return self.client.xlen(stream_key)


class FeatureStore:
    """
    Redis-backed feature store for precomputed audio and user features.
    Used by the recommendation system for fast feature lookups.

    Keys:
      - svaraloka:features:track:{track_id} — audio features hash
      - svaraloka:features:user:{user_id}   — user preference features
      - svaraloka:features:global           — global aggregates
    """

    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or REDIS_URL
        self._client = None

    @property
    def client(self):
        if self._client is None and redis:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
        return self._client

    def store_track_features(self, track_id: str, features: Dict[str, Any]):
        """Store precomputed track audio features."""
        if not self.client:
            return
        key = f"svaraloka:features:track:{track_id}"
        # Flatten nested dicts for Redis hash
        flat = {}
        for k, v in features.items():
            if isinstance(v, (dict, list)):
                flat[k] = json.dumps(v)
            elif v is not None:
                flat[k] = str(v)
        self.client.hset(key, mapping=flat)
        self.client.expire(key, 86400 * 7)  # 7 day TTL

    def get_track_features(self, track_id: str) -> Dict[str, Any]:
        """Retrieve cached track features."""
        if not self.client:
            return {}
        key = f"svaraloka:features:track:{track_id}"
        data = self.client.hgetall(key)
        if not data:
            return {}

        # Parse JSON fields back
        for k, v in data.items():
            try:
                data[k] = json.loads(v)
            except (json.JSONDecodeError, TypeError):
                try:
                    data[k] = float(v)
                except ValueError:
                    pass
        return data

    def store_user_features(self, user_id: str, features: Dict[str, Any]):
        """Store precomputed user preference features."""
        if not self.client:
            return
        key = f"svaraloka:features:user:{user_id}"
        flat = {}
        for k, v in features.items():
            if isinstance(v, (dict, list)):
                flat[k] = json.dumps(v)
            elif v is not None:
                flat[k] = str(v)
        self.client.hset(key, mapping=flat)
        self.client.expire(key, 3600)  # 1 hour TTL

    def get_user_features(self, user_id: str) -> Dict[str, Any]:
        """Retrieve cached user features."""
        if not self.client:
            return {}
        key = f"svaraloka:features:user:{user_id}"
        return self.client.hgetall(key)

    def update_global_stats(self, stats: Dict[str, Any]):
        """Update global aggregate statistics."""
        if not self.client:
            return
        key = "svaraloka:features:global"
        flat = {k: json.dumps(v) if isinstance(v, (dict, list)) else str(v)
                for k, v in stats.items() if v is not None}
        self.client.hset(key, mapping=flat)

    def get_global_stats(self) -> Dict[str, Any]:
        """Get global aggregates."""
        if not self.client:
            return {}
        return self.client.hgetall("svaraloka:features:global")


class PipelineOrchestrator:
    """
    Coordinates async processing jobs via Redis queues.
    Manages the flow: upload → analyze → embed → index → feature store.
    """

    QUEUES = {
        "analyze": "svaraloka:pipeline:analyze",
        "embed": "svaraloka:pipeline:embed",
        "index": "svaraloka:pipeline:index",
        "feature_store": "svaraloka:pipeline:feature_store",
        "recommendation_refresh": "svaraloka:pipeline:rec_refresh",
    }

    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or REDIS_URL
        self._client = None

    @property
    def client(self):
        if self._client is None and redis:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
        return self._client

    def submit_job(self, queue: str, job_data: Dict[str, Any]) -> str:
        """Submit a job to a processing queue."""
        if not self.client:
            return ""
        job_id = str(uuid.uuid4())[:8]
        job = {"job_id": job_id, "data": json.dumps(job_data), "submitted_at": datetime.utcnow().isoformat()}
        queue_key = self.QUEUES.get(queue, f"svaraloka:pipeline:{queue}")
        self.client.rpush(queue_key, json.dumps(job))
        return job_id

    def get_next_job(self, queue: str, timeout: int = 0) -> Optional[Dict[str, Any]]:
        """Pop the next job from a queue."""
        if not self.client:
            return None
        queue_key = self.QUEUES.get(queue, f"svaraloka:pipeline:{queue}")
        if timeout > 0:
            result = self.client.blpop(queue_key, timeout=timeout)
            if result:
                return json.loads(result[1])
        else:
            result = self.client.lpop(queue_key)
            if result:
                return json.loads(result)
        return None

    def queue_length(self, queue: str) -> int:
        """Get number of pending jobs in a queue."""
        if not self.client:
            return 0
        queue_key = self.QUEUES.get(queue, f"svaraloka:pipeline:{queue}")
        return self.client.llen(queue_key)

    def get_pipeline_status(self) -> Dict[str, int]:
        """Get status of all pipeline queues."""
        return {name: self.queue_length(name) for name in self.QUEUES}
