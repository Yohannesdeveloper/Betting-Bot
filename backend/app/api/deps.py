from typing import Any

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client

from app.config.settings import get_settings
from app.models.enums import AdminRole
from app.repositories.supabase_client import get_supabase_admin
from app.security.auth import SlidingWindowRateLimiter, has_required_role, verify_supabase_jwt

bearer_scheme = HTTPBearer(auto_error=False)
_rate_limiter = SlidingWindowRateLimiter(max_requests=get_settings().RATE_LIMIT_PER_MINUTE, window_seconds=60)


def get_db() -> Client:
    return get_supabase_admin()


def rate_limit_request(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    _rate_limiter.check(client_ip)


def get_current_admin(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    rate_limit_request(request)
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token.")

    settings = get_settings()
    user_id: str | None = None
    if settings.SUPABASE_JWT_SECRET:
        try:
            claims = verify_supabase_jwt(credentials.credentials)
            user_id = claims.get("sub")
        except HTTPException:
            user_id = None

    if not user_id:
        try:
            user_resp = db.auth.get_user(credentials.credentials)
            user_id = user_resp.user.id if user_resp and user_resp.user else None
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
            ) from exc

    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")

    res = db.table("admin_profiles").select("*").eq("id", user_id).limit(1).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin profile not found.")

    profile = res.data[0]
    if not profile.get("is_active"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin account is inactive.")
    return profile


def require_role(minimum_role: AdminRole):
    def _checker(admin: dict[str, Any] = Depends(get_current_admin)) -> dict[str, Any]:
        role = AdminRole(admin["role"])
        if not has_required_role(role, minimum_role):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")
        return admin

    return _checker


def verify_cron_secret(x_cron_secret: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if not settings.CRON_JOB_SECRET or x_cron_secret != settings.CRON_JOB_SECRET:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid cron secret.")
