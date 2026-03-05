"""
Svaraloka — API Rate Limiter Middleware

Sliding window rate limiter using Redis.
Supports per-user and per-IP limiting.

Usage in FastAPI:
    from rate_limit import RateLimiter, rate_limit
    limiter = RateLimiter()
    app.middleware("http")(limiter.middleware)
"""

import os
import time
import json
from typing import Optional

try:
    import redis
except ImportError:
    redis = None

from fastapi import Request, Response
from fastapi.responses import JSONResponse

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")


class RateLimiter:
    """
    Sliding window rate limiter backed by Redis.

    Limits:
      - Default: 60 requests/minute per client
      - Generate endpoints: 10 requests/minute
      - Upload endpoints: 20 requests/minute
    """

    # Route-specific limits: (max_requests, window_seconds)
    ROUTE_LIMITS = {
        "/api/generate": (10, 60),
        "/api/generate-binaural": (20, 60),
        "/api/upload": (20, 60),
        "/api/chat": (30, 60),
        "/api/recommend": (30, 60),
    }

    DEFAULT_LIMIT = (60, 60)  # 60 req/min default

    def __init__(self, redis_url: str = None, enabled: bool = True):
        self.redis_url = redis_url or REDIS_URL
        self.enabled = enabled
        self._client = None

    @property
    def client(self):
        if self._client is None and redis:
            try:
                self._client = redis.from_url(self.redis_url, decode_responses=True)
            except Exception:
                pass
        return self._client

    def _get_client_id(self, request: Request) -> str:
        """Extract client identifier from request."""
        # Try API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"apikey:{api_key[:16]}"

        # Try auth header
        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Bearer "):
            return f"token:{auth[7:23]}"

        # Fall back to IP
        forwarded = request.headers.get("X-Forwarded-For")
        ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
        return f"ip:{ip}"

    def _get_limit(self, path: str) -> tuple:
        """Get rate limit for a given path."""
        for route, limit in self.ROUTE_LIMITS.items():
            if path.startswith(route):
                return limit
        return self.DEFAULT_LIMIT

    async def middleware(self, request: Request, call_next):
        """FastAPI middleware for rate limiting."""
        if not self.enabled or not self.client:
            return await call_next(request)

        # Skip health checks
        if request.url.path in ("/api/health", "/metrics"):
            return await call_next(request)

        client_id = self._get_client_id(request)
        max_requests, window = self._get_limit(request.url.path)

        # Sliding window counter
        key = f"svaraloka:ratelimit:{client_id}:{request.url.path}"
        now = time.time()

        pipe = self.client.pipeline()
        pipe.zremrangebyscore(key, 0, now - window)  # Remove expired
        pipe.zadd(key, {str(now): now})               # Add current
        pipe.zcard(key)                                # Count in window
        pipe.expire(key, window)                       # TTL
        results = pipe.execute()

        current_count = results[2]

        if current_count > max_requests:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "limit": max_requests,
                    "window_seconds": window,
                    "retry_after": window,
                },
                headers={
                    "X-RateLimit-Limit": str(max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(now + window)),
                    "Retry-After": str(window),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(max_requests)
        response.headers["X-RateLimit-Remaining"] = str(max(0, max_requests - current_count))
        response.headers["X-RateLimit-Reset"] = str(int(now + window))

        return response
