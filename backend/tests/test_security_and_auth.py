from datetime import datetime, timedelta, timezone
import jwt
import pytest
from fastapi import HTTPException

from app.models.enums import AdminRole
from app.security.auth import (
    SlidingWindowRateLimiter,
    has_required_role,
    verify_supabase_jwt,
    verify_telegram_webhook_secret,
)


def test_jwt_validation_success(monkeypatch):
    secret = "test-super-secret-jwt-key-32-chars"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    from app.config.settings import get_settings

    get_settings.cache_clear()
    token = jwt.encode(
        {
            "sub": "admin-uuid-1",
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        },
        secret,
        algorithm="HS256",
    )
    claims = verify_supabase_jwt(token)
    assert claims["sub"] == "admin-uuid-1"
    get_settings.cache_clear()


def test_jwt_validation_expired(monkeypatch):
    secret = "test-super-secret-jwt-key-32-chars"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    from app.config.settings import get_settings

    get_settings.cache_clear()
    token = jwt.encode(
        {
            "sub": "admin-uuid-1",
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        secret,
        algorithm="HS256",
    )
    with pytest.raises(HTTPException) as exc:
        verify_supabase_jwt(token)
    assert exc.value.status_code == 401
    get_settings.cache_clear()


def test_rbac_hierarchy():
    assert has_required_role(AdminRole.SUPER_ADMIN, AdminRole.ADMIN)
    assert has_required_role(AdminRole.ADMIN, AdminRole.EDITOR)
    assert not has_required_role(AdminRole.VIEWER, AdminRole.EDITOR)
    assert not has_required_role(AdminRole.EDITOR, AdminRole.ADMIN)


def test_webhook_secret_validation(monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "expected-secret")
    from app.config.settings import get_settings

    get_settings.cache_clear()
    verify_telegram_webhook_secret("expected-secret")
    with pytest.raises(HTTPException) as exc:
        verify_telegram_webhook_secret("wrong-secret")
    assert exc.value.status_code == 403
    get_settings.cache_clear()


def test_rate_limiter_blocks_excess():
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    limiter.check("127.0.0.1")
    limiter.check("127.0.0.1")
    with pytest.raises(HTTPException) as exc:
        limiter.check("127.0.0.1")
    assert exc.value.status_code == 429
