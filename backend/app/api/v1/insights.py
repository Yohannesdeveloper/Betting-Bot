from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from supabase import Client

from app.api.deps import get_db, require_role
from app.models.enums import AdminRole
from app.schemas.common import AdminCreateIn, AdminUpdateIn, IntegrationUpdateIn, ReportExportIn
from app.services.analytics_service import AnalyticsService
from app.services.audit_service import AuditService
from app.services.report_service import ReportService

router = APIRouter(tags=["Analytics, Reports, Integrations & Governance"])


@router.get("/api/v1/analytics/overview")
async def analytics_overview(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    return AnalyticsService(db).get_overview(date_from=date_from, date_to=date_to)


@router.get("/api/v1/analytics/growth")
async def analytics_growth(
    days: int = Query(default=30, ge=1, le=365),
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return AnalyticsService(db).get_user_growth(days=days)


@router.post("/api/v1/reports/export")
async def export_report(
    body: ReportExportIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> Response:
    content, filename, media_type = ReportService(db).build_report(
        report_type=body.report_type,
        fmt=body.format,
        period=body.period,
        date_from=body.date_from,
        date_to=body.date_to,
    )
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="report.export",
        resource_type="reports",
        resource_id=body.report_type.value,
        metadata={"format": body.format.value, "period": body.period},
        ip_address=request.client.host if request.client else None,
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/v1/integrations")
async def list_integrations(
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return db.table("integration_settings").select("*").order("provider_key").execute().data or []


@router.put("/api/v1/integrations")
async def update_integration(
    body: IntegrationUpdateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.SUPER_ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    if body.is_enabled and not body.compliance_verified:
        raise HTTPException(
            status_code=400,
            detail="External tracking cannot be enabled until compliance_verified is true (official API docs, legal authorization, privacy, and age/jurisdiction safeguards).",
        )
    row = (
        db.table("integration_settings")
        .upsert({**body.model_dump(), "updated_by": admin["id"]}, on_conflict="provider_key")
        .execute()
        .data[0]
    )
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="integration.update",
        resource_type="integration_settings",
        resource_id=body.provider_key,
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.get("/api/v1/admins")
async def list_admins(
    _: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return db.table("admin_profiles").select("*").order("created_at", desc=True).execute().data or []


@router.post("/api/v1/admins")
async def create_admin(
    body: AdminCreateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.SUPER_ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    invited = db.auth.admin.invite_user_by_email(body.email)
    user_id = invited.user.id
    row = (
        db.table("admin_profiles")
        .upsert(
            {
                "id": user_id,
                "email": body.email,
                "full_name": body.full_name,
                "role": body.role.value,
                "is_active": True,
            },
            on_conflict="id",
        )
        .execute()
        .data[0]
    )
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="admin.invite",
        resource_type="admin_profiles",
        resource_id=user_id,
        metadata={"email": body.email, "role": body.role.value},
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.patch("/api/v1/admins/{admin_id}")
async def update_admin(
    admin_id: str,
    body: AdminUpdateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.SUPER_ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    updates = {k: (v.value if hasattr(v, "value") else v) for k, v in body.model_dump(exclude_none=True).items()}
    res = db.table("admin_profiles").update(updates).eq("id", admin_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Admin not found.")
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="admin.update",
        resource_type="admin_profiles",
        resource_id=admin_id,
        metadata=updates,
        ip_address=request.client.host if request.client else None,
    )
    return res.data[0]


@router.get("/api/v1/audit-logs")
async def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return db.table("audit_logs").select("*").order("created_at", desc=True).limit(limit).execute().data or []
