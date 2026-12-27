from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from supabase import Client

from app.api.deps import get_db, require_role
from app.models.enums import AdminRole
from app.repositories.content_repo import ContentRepository
from app.schemas.common import BotMessageUpsertIn, BotSettingUpdateIn, MenuItemIn, TranslationIn
from app.services.audit_service import AuditService

router = APIRouter(prefix="/api/v1/bot-content", tags=["Bot Content"])


@router.get("/settings")
async def list_settings(
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return ContentRepository(db).get_settings()


@router.put("/settings")
async def update_setting(
    body: BotSettingUpdateIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    row = ContentRepository(db).upsert_setting(body.key, body.value, body.description, admin["id"])
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="bot_setting.update",
        resource_type="bot_settings",
        resource_id=body.key,
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.get("/messages")
async def list_messages(
    message_key: str | None = None,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return ContentRepository(db).get_messages(message_key)


@router.put("/messages")
async def upsert_message(
    body: BotMessageUpsertIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    data = {**body.model_dump(), "language": body.language.value, "updated_by": admin["id"]}
    row = ContentRepository(db).upsert_message(data)
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="bot_message.upsert",
        resource_type="bot_messages",
        resource_id=f"{body.message_key}:{body.language.value}",
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.delete("/messages/{message_id}")
async def delete_message(
    message_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, bool]:
    ContentRepository(db).delete_message(message_id)
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="bot_message.delete",
        resource_type="bot_messages",
        resource_id=message_id,
        ip_address=request.client.host if request.client else None,
    )
    return {"deleted": True}


@router.get("/menus")
async def list_menus(
    menu_location: str | None = None,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return ContentRepository(db).get_menu_items(menu_location)


@router.post("/menus")
async def create_menu(
    body: MenuItemIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    row = ContentRepository(db).create_menu_item(body.model_dump())
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="menu_item.create",
        resource_type="menu_items",
        resource_id=row["id"],
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.put("/menus/{item_id}")
async def update_menu(
    item_id: str,
    body: MenuItemIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    row = ContentRepository(db).update_menu_item(item_id, body.model_dump())
    if not row:
        raise HTTPException(status_code=404, detail="Menu item not found.")
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="menu_item.update",
        resource_type="menu_items",
        resource_id=item_id,
        ip_address=request.client.host if request.client else None,
    )
    return row


@router.delete("/menus/{item_id}")
async def delete_menu(
    item_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.ADMIN)),
    db: Client = Depends(get_db),
) -> dict[str, bool]:
    ContentRepository(db).delete_menu_item(item_id)
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="menu_item.delete",
        resource_type="menu_items",
        resource_id=item_id,
        ip_address=request.client.host if request.client else None,
    )
    return {"deleted": True}


@router.get("/translations")
async def list_translations(
    namespace: str | None = None,
    _: dict[str, Any] = Depends(require_role(AdminRole.VIEWER)),
    db: Client = Depends(get_db),
) -> list[dict[str, Any]]:
    return ContentRepository(db).get_translations(namespace)


@router.put("/translations")
async def upsert_translation(
    body: TranslationIn,
    request: Request,
    admin: dict[str, Any] = Depends(require_role(AdminRole.EDITOR)),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    row = ContentRepository(db).upsert_translation(body.model_dump())
    AuditService(db).log(
        actor_type="admin",
        actor_id=admin["id"],
        action="translation.upsert",
        resource_type="translations",
        resource_id=f"{body.namespace}:{body.key}",
        ip_address=request.client.host if request.client else None,
    )
    return row
