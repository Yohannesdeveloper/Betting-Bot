from typing import Any

from aiogram.types import Update
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from supabase import Client

from app.api.deps import get_current_admin, get_db, verify_cron_secret
from app.config.settings import get_settings
from app.repositories.broadcast_repo import BroadcastRepository
from app.repositories.user_repo import UserRepository
from app.security.auth import verify_telegram_webhook_secret
from app.services.audit_service import AuditService
from app.services.broadcast_service import BroadcastService

router = APIRouter()


@router.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/webhook/telegram", tags=["Telegram"])
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, bool]:
    verify_telegram_webhook_secret(x_telegram_bot_api_secret_token)
    bot = getattr(request.app.state, "bot", None)
    dp = getattr(request.app.state, "dp", None)
    if not bot or not dp:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Telegram bot is not initialized.",
        )
    payload = await request.json()
    update = Update.model_validate(payload, context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}


@router.get("/api/v1/auth/me", tags=["Auth"])
async def get_me(admin: dict[str, Any] = Depends(get_current_admin)) -> dict[str, Any]:
    return admin


@router.post("/api/v1/jobs/run-broadcasts", tags=["Jobs"])
async def run_due_broadcasts(
    request: Request,
    _: None = Depends(verify_cron_secret),
    db: Client = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    bot = getattr(request.app.state, "bot", None)
    if not bot:
        if not settings.TELEGRAM_BOT_TOKEN:
            raise HTTPException(status_code=503, detail="TELEGRAM_BOT_TOKEN is not configured.")
        from app.bot.dispatcher import create_bot

        bot = create_bot(settings.TELEGRAM_BOT_TOKEN)

    bc_repo = BroadcastRepository(db)
    user_repo = UserRepository(db)
    service = BroadcastService(bc_repo, user_repo)
    due = bc_repo.get_due_broadcasts()

    processed: list[str] = []
    for bc in due:
        media_asset = None
        if bc.get("media_asset_id"):
            res = db.table("media_assets").select("*").eq("id", bc["media_asset_id"]).limit(1).execute()
            media_asset = res.data[0] if res.data else None
        await service.process_broadcast(bot, bc, media_asset=media_asset)
        processed.append(bc["id"])

    AuditService(db).log(
        actor_type="cron",
        actor_id="supabase_cron",
        action="job.run_broadcasts",
        resource_type="broadcasts",
        metadata={"processed_count": len(processed), "broadcast_ids": processed},
    )
    return {"processed": len(processed), "broadcast_ids": processed}
