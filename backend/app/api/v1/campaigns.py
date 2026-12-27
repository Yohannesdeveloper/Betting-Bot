from typing import Any
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from supabase import Client

from app.api.deps import get_db, require_role
from app.models.enums import AdminRole, BroadcastStatus
from app.repositories.broadcast_repo import BroadcastRepository
from app.repositories.user_repo import UserRepository
from app.schemas.common import BroadcastCreateIn, BroadcastPreviewIn, BroadcastScheduleIn, TemplateIn
from app.services.audit_service import AuditService
from app.services.broadcast_service import BroadcastService

router = APIRouter(tags=["Campaigns & Media"])


# --- Templates ---
@router.get("/api/v1/templates")
async def list_templates(
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return BroadcastRepository(db).list_templates()


@router.post("/api/v1/templates")
async def create_template(
    body: TemplateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    row = BroadcastRepository(db).create_template({**body.model_dump(), "created_by": admin["id"]})
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="template.create",
        resource_type="message_templates",
        resource_id=row["id"],
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.put("/api/v1/templates/{template_id}")
async def update_template(
    template_id: str,
    body: TemplateIn,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    row = BroadcastRepository(db).update_template(template_id, body.model_dump())
    if not row:
        raise HTTPException(status_code=404, detail="Template not found.")
    return row


@router.delete("/api/v1/templates/{template_id}")
async def delete_template(
    template_id: str,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, bool]:
    BroadcastRepository(db).delete_template(template_id)
    return {"deleted": True}


# --- Broadcasts ---
@router.get("/api/v1/broadcasts")
async def list_broadcasts(
    status: str | None = None,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return BroadcastRepository(db).list_broadcasts(status)


@router.post("/api/v1/broadcasts")
async def create_broadcast(
    body: BroadcastCreateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    payload = body.model_dump()
    if payload.get("scheduled_at"):
        payload["scheduled_at"] = payload["scheduled_at"].isoformat()
        payload["status"] = BroadcastStatus.SCHEDULED.value
    else:
        payload["status"] = BroadcastStatus.DRAFT.value
    payload["created_by"] = admin["id"]
    row = BroadcastRepository(db).create_broadcast(payload)
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="broadcast.create",
        resource_type="broadcasts",
        resource_id=row["id"],
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.get("/api/v1/broadcasts/{broadcast_id}")
async def get_broadcast(
    broadcast_id: str,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    bc = BroadcastRepository(db).get_broadcast(broadcast_id)
    if not bc:
        raise HTTPException(status_code=404, detail="Broadcast not found.")
    return bc


@router.post("/api/v1/broadcasts/{broadcast_id}/schedule")
async def schedule_broadcast(
    broadcast_id: str,
    body: BroadcastScheduleIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    updated = BroadcastRepository(db).update_broadcast(
        broadcast_id,
        {"status": BroadcastStatus.SCHEDULED.value, "scheduled_at": body.scheduled_at.isoformat()},
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Broadcast not found.")
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="broadcast.schedule",
        resource_type="broadcasts",
        resource_id=broadcast_id,
        metadata={"scheduled_at": body.scheduled_at.isoformat()},
        ip_address=request.client.host if request.client else None,
    )
    return updated


@router.post("/api/v1/broadcasts/{broadcast_id}/cancel")
async def cancel_broadcast(
    broadcast_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    updated = BroadcastRepository(db).update_broadcast(
        broadcast_id,
        {"status": BroadcastStatus.CANCELLED.value},
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Broadcast not found.")
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="broadcast.cancel",
        resource_type="broadcasts",
        resource_id=broadcast_id,
        ip_address=request.client.host if request.client else None,
    )
    return updated


@router.delete("/api/v1/broadcasts/{broadcast_id}")
async def delete_broadcast(
    broadcast_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, bool]:
    BroadcastRepository(db).delete_broadcast(broadcast_id)
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="broadcast.delete",
        resource_type="broadcasts",
        resource_id=broadcast_id,
        ip_address=request.client.host if request.client else None,
    )
    return {"deleted": True}


@router.post("/api/v1/broadcasts/{broadcast_id}/send-now")
async def send_broadcast_now(
    broadcast_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    bc_repo = BroadcastRepository(db)
    bc = bc_repo.get_broadcast(broadcast_id)
    if not bc:
        raise HTTPException(status_code=404, detail="Broadcast not found.")
    bot = getattr(request.app.state, "bot", None)
    if not bot:
        raise HTTPException(status_code=503, detail="Telegram bot is not initialized.")
    media_asset = None
    if bc.get("media_asset_id"):
        res = db.table("media_assets").select("*").eq("id", bc["media_asset_id"]).limit(1).execute()
        media_asset = res.data[0] if res.data else None
    result = await BroadcastService(bc_repo, UserRepository(db)).process_broadcast(bot, bc, media_asset=media_asset)
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="broadcast.send_now",
        resource_type="broadcasts",
        resource_id=broadcast_id,
        ip_address=request.client.host if request.client else None,
    )
    return result


@router.post("/api/v1/broadcasts/{broadcast_id}/preview")
async def preview_broadcast(
    broadcast_id: str,
    body: BroadcastPreviewIn,
    request: Request,
    _: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    bc = BroadcastRepository(db).get_broadcast(broadcast_id)
    if not bc:
        raise HTTPException(status_code=404, detail="Broadcast not found.")
    bot = getattr(request.app.state, "bot", None)
    if not bot:
        raise HTTPException(status_code=503, detail="Telegram bot is not initialized for previews.")
    service = BroadcastService(BroadcastRepository(db), UserRepository(db))
    text = bc["content_am"] if body.language.value == "am" else bc["content_en"]
    msg_id = await service.send_single_message(
        bot,
        chat_id=body.telegram_user_id,
        text=f"[PREVIEW]\n{text}",
        buttons=bc.get("buttons") or [],
        language=body.language.value,
    )
    return {"sent": True, "telegram_message_id": msg_id}


@router.get("/api/v1/broadcasts/{broadcast_id}/deliveries")
async def list_broadcast_deliveries(
    broadcast_id: str,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return BroadcastRepository(db).list_deliveries(broadcast_id)


# --- Media Library ---
@router.get("/api/v1/media")
async def list_media(
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return db.table("media_assets").select("*").order("created_at", desc=True).execute().data or []


@router.post("/api/v1/media")
async def upload_media(
    file: UploadFile = File(...),
    media_type: str = Form(default="image"),
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    if media_type not in ("image", "video", "document"):
        raise HTTPException(status_code=400, detail="Invalid media_type.")
    content = await file.read()
    ext = (file.filename or "file").split(".")[-1]
    storage_path = f"{media_type}/{uuid.uuid4().hex}.{ext}"
    db.storage.from_("bot-media").upload(
        path=storage_path,
        file=content,
        file_options={"content-type": file.content_type or "application/octet-stream"},
    )
    public_url = db.storage.from_("bot-media").get_public_url(storage_path)
    row = (
        db.table("media_assets")
        .insert(
            {
                "file_name": file.filename or storage_path,
                "storage_bucket": "bot-media",
                "storage_path": storage_path,
                "public_url": public_url,
                "media_type": media_type,
                "mime_type": file.content_type or "application/octet-stream",
                "file_size_bytes": len(content),
                "uploaded_by": admin["id"],
            }
        )
        .execute()
        .data[0]
    )
    return row


@router.delete("/api/v1/media/{media_id}")
async def delete_media(
    media_id: str,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, bool]:
    res = db.table("media_assets").select("*").eq("id", media_id).limit(1).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Media not found.")
    asset = res.data[0]
    db.storage.from_(asset["storage_bucket"]).remove([asset["storage_path"]])
    db.table("media_assets").delete().eq("id", media_id).execute()
    return {"deleted": True}
