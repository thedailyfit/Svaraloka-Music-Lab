"""
Svaraloka Music Lab — Authentication Middleware

Provides API key and optional JWT authentication for all gateway routes.

Usage in api-gateway:
    from auth import require_api_key, get_current_user

    @app.get("/api/tracks")
    async def list_tracks(user = Depends(get_current_user)):
        ...

Environment variables:
    SVARALOKA_API_KEYS  — Comma-separated list of valid API keys
    JWT_SECRET          — Secret for JWT token validation
    AUTH_ENABLED        — Set to "false" to disable auth (dev mode)
"""

import os
import time
import hashlib
import hmac
from typing import Optional
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# ─── Config ──────────────────────────────────────────────

AUTH_ENABLED = os.environ.get("AUTH_ENABLED", "false").lower() == "true"
API_KEYS = set(
    k.strip()
    for k in os.environ.get("SVARALOKA_API_KEYS", "dev-key-svaraloka").split(",")
    if k.strip()
)
JWT_SECRET = os.environ.get("JWT_SECRET", "svaraloka-dev-secret-change-me")

_bearer = HTTPBearer(auto_error=False)

# ─── API Key Auth ────────────────────────────────────────


def _check_api_key(request: Request) -> Optional[str]:
    """Extract and validate API key from header or query param."""
    key = request.headers.get("X-API-Key") or request.query_params.get("api_key")
    if key and key in API_KEYS:
        return key
    return None


# ─── JWT Auth (lightweight, no external deps) ───────────


def _decode_jwt(token: str) -> Optional[dict]:
    """Decode a simple HS256 JWT without external libraries."""
    import base64
    import json

    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None

        # Verify signature
        signing_input = f"{parts[0]}.{parts[1]}".encode()
        signature = hmac.new(JWT_SECRET.encode(), signing_input, hashlib.sha256).digest()
        expected_sig = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()

        if not hmac.compare_digest(expected_sig, parts[2]):
            return None

        # Decode payload
        payload_b64 = parts[1] + "=" * (4 - len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))

        # Check expiry
        if "exp" in payload and payload["exp"] < time.time():
            return None

        return payload
    except Exception:
        return None


def create_token(user_id: str, role: str = "user", ttl: int = 86400) -> str:
    """Create a signed JWT token (for dev/testing)."""
    import base64
    import json

    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}).encode()
    ).rstrip(b"=").decode()

    payload_data = {
        "sub": user_id,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + ttl,
    }
    payload = base64.urlsafe_b64encode(
        json.dumps(payload_data).encode()
    ).rstrip(b"=").decode()

    signing_input = f"{header}.{payload}".encode()
    signature = hmac.new(JWT_SECRET.encode(), signing_input, hashlib.sha256).digest()
    sig = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()

    return f"{header}.{payload}.{sig}"


# ─── User model ──────────────────────────────────────────


class AuthUser:
    """Authenticated user context."""

    def __init__(self, user_id: str = "anonymous", role: str = "user", method: str = "none"):
        self.user_id = user_id
        self.role = role
        self.method = method  # "api_key", "jwt", or "none"

    @property
    def is_admin(self):
        return self.role == "admin"


# ─── Dependency ──────────────────────────────────────────


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> AuthUser:
    """
    FastAPI dependency — resolves the current user.

    Authentication methods (tried in order):
      1. Bearer JWT token
      2. X-API-Key header / ?api_key= param
      3. If AUTH_ENABLED=false, allow anonymous access
    """
    # Skip auth in dev mode
    if not AUTH_ENABLED:
        return AuthUser(user_id="dev-user", role="admin", method="none")

    # Try JWT
    if credentials and credentials.credentials:
        payload = _decode_jwt(credentials.credentials)
        if payload:
            return AuthUser(
                user_id=payload.get("sub", "unknown"),
                role=payload.get("role", "user"),
                method="jwt",
            )

    # Try API key
    api_key = _check_api_key(request)
    if api_key:
        return AuthUser(user_id=f"apikey:{api_key[:8]}", role="user", method="api_key")

    raise HTTPException(
        status_code=401,
        detail="Authentication required. Provide a Bearer token or X-API-Key header.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def require_admin(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    """Require admin role."""
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
