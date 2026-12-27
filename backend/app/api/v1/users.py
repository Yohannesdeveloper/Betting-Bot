from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from supabase import Client

from app.api.deps import get_db, require_role
from app.models.enums import AdminRole
from app.repositories.user_repo import UserRepository
from app.schemas.common import PaginatedResponse, UserStatusUpdateIn
from app.services.audit_service import AuditService
from app.services.user_service import UserService
from app.utils.excel_export import generate_csv_report

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get("", response_model=PaginatedResponse)
async def list_users(
    search: str | None = None,
    language: str | None = None,
    is_subscribed: bool | None = None,
    account_status: str | None = None,
    consent_status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> PaginatedResponse:
    repo = UserRepository(db)
    items, total = repo.list_users(
        search=search,
        language=language,
        is_subscribed=is_subscribed,
        account_status=account_status,
        consent_status=consent_status,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/export")
async def export_users_csv(
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> Response:
    repo = UserRepository(db)
    items, _ = repo.list_users(page=1, page_size=5000)
    headers = ["ID", "Telegram ID", "Username", "First Name", "Language", "Subscribed", "Consent", "Status", "Registered At"]
    rows = [
        [
            u["id"],
            u["telegram_user_id"],
            u.get("username") or "",
            u.get("first_name") or "",
            u.get("preferred_language", "en"),
            u.get("is_subscribed", False),
            u.get("consent_status", ""),
            u.get("account_status", ""),
            u.get("registered_at", ""),
        ]
        for u in items
    ]
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="users.export_csv",
        resource_type="telegram_users",
        metadata={"exported_rows": len(rows)},
        ip_address=request.client.host if request.client else None,
    )
    csv_bytes = generate_csv_report(headers=headers, rows=rows)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="telegram_users.csv"'},
    )


@router.get("/{user_id}")
async def get_user_detail(
    user_id: str,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    consents = (
        db.table("user_consents")
        .select("*")
        .eq("user_id", user_id)
        .order("recorded_at", desc=True)
        .execute()
        .data
        or []
    )
    return {"user": user, "consents": consents}


@router.patch("/{user_id}/status")
async def update_user_status(
    user_id: str,
    body: UserStatusUpdateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    repo = UserRepository(db)
    updated = repo.update_user(user_id, {"account_status": body.account_status.value})
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="user.status_update",
        resource_type="telegram_users",
        resource_id=user_id,
        metadata={"account_status": body.account_status.value, "reason": body.reason},
        ip_address=request.client.host if request.client else None,
    )
    return updated


@router.post("/{user_id}/deletion-request")
async def process_deletion_request(
    user_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    service = UserService(UserRepository(db), AuditService(db))
    updated = service.anonymize_user(
        user_id,
        admin_id=admin["id"],
        ip_address=request.client.host if request.client else None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return updated
