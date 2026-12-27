import time
from collections import defaultdict, deque
from typing import Any

import jwt
from fastapi import HTTPException, status

from app.config.settings import get_settings
from app.models.enums import AdminRole


ROLE_HIERARCHY: dict[AdminRole, int] = {
    AdminRole.VIEWER: 1,
    AdminRole.EDITOR: 2,
    AdminRole.ADMIN: 3,
    AdminRole.SUPER_ADMIN: 4,
}


def verify_supabase_jwt(token: str) -> dict[str, Any]:
    """Validate a Supabase Auth JWT server-side."""
    settings = get_settings()
    if not settings.SUPABASE_JWT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SUPABASE_JWT_SECRET is not configured on the backend.",
        )
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc


def has_required_role(user_role: AdminRole, minimum_role: AdminRole) -> bool:
    """Check whether user_role meets or exceeds minimum_role."""
    return ROLE_HIERARCHY.get(user_role, 0) >= ROLE_HIERARCHY.get(minimum_role, 99)


def verify_telegram_webhook_secret(header_secret: str | None) -> None:
    """Validate X-Telegram-Bot-Api-Secret-Token header."""
    settings = get_settings()
    if not settings.TELEGRAM_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram webhook secret is not configured.",
        )
    if not header_secret or header_secret != settings.TELEGRAM_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Telegram webhook secret.",
        )


class SlidingWindowRateLimiter:
    """Simple in-memory sliding-window rate limiter per client key."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        bucket = self._buckets[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again shortly.",
            )
        bucket.append(now)
