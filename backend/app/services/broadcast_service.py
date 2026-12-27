import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.models.enums import BroadcastStatus, DeliveryStatus
from app.repositories.broadcast_repo import BroadcastRepository
from app.repositories.user_repo import UserRepository

logger = logging.getLogger(__name__)


def build_broadcast_keyboard(buttons: list[dict[str, Any]], language: str) -> InlineKeyboardMarkup | None:
    if not buttons:
        return None
    rows: list[list[InlineKeyboardButton]] = []
    for btn in buttons:
        label = btn.get("label_am") if language == "am" else btn.get("label_en")
        label = label or btn.get("label") or "Open"
        url = btn.get("url")
        callback_data = btn.get("callback_data")
        if url:
            rows.append([InlineKeyboardButton(text=label, url=url)])
        elif callback_data:
            rows.append([InlineKeyboardButton(text=label, callback_data=callback_data)])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


class BroadcastService:
    """Handles scheduled broadcast execution, duplicate prevention, rate-limiting, and opt-out enforcement."""

    def __init__(self, repo: BroadcastRepository, user_repo: UserRepository) -> None:
        self.repo = repo
        self.user_repo = user_repo

    async def send_single_message(
        self,
        bot: Bot,
        *,
        chat_id: int,
        text: str,
        buttons: list[dict[str, Any]],
        language: str,
        media_asset: dict[str, Any] | None = None,
    ) -> int:
        markup = build_broadcast_keyboard(buttons, language)
        if media_asset:
            media_ref = media_asset.get("telegram_file_id") or media_asset.get("public_url")
            media_type = media_asset.get("media_type")
            if media_type == "image" and media_ref:
                msg = await bot.send_photo(chat_id=chat_id, photo=media_ref, caption=text, reply_markup=markup, parse_mode="HTML")
                return msg.message_id
            if media_type == "video" and media_ref:
                msg = await bot.send_video(chat_id=chat_id, video=media_ref, caption=text, reply_markup=markup, parse_mode="HTML")
                return msg.message_id
        msg = await bot.send_message(chat_id=chat_id, text=text, reply_markup=markup, parse_mode="HTML")
        return msg.message_id

    async def process_broadcast(self, bot: Bot, broadcast: dict[str, Any], media_asset: dict[str, Any] | None = None) -> dict[str, Any]:
        broadcast_id = broadcast["id"]
        audience = broadcast.get("target_audience") or {}
        languages = audience.get("languages") or ["en", "am"]
        subscribed_only = audience.get("subscribed_only", True)

        recipients = self.user_repo.list_eligible_broadcast_recipients(
            languages=languages,
            subscribed_only=subscribed_only,
        )

        self.repo.update_broadcast(
            broadcast_id,
            {
                "status": BroadcastStatus.PROCESSING.value,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "total_targeted": len(recipients),
            },
        )

        sent_count = 0
        failed_count = 0

        for recipient in recipients:
            # Check cancellation mid-run
            latest_bc = self.repo.get_broadcast(broadcast_id)
            if latest_bc and latest_bc.get("status") == BroadcastStatus.CANCELLED.value:
                break

            user_id = recipient["id"]
            # Duplicate delivery prevention
            existing_delivery = self.repo.get_delivery(broadcast_id, user_id)
            if existing_delivery and existing_delivery.get("status") == DeliveryStatus.SENT.value:
                sent_count += 1
                continue

            # Immediate opt-out enforcement: re-fetch user status right before sending
            fresh_user = self.user_repo.get_by_id(user_id)
            if (
                not fresh_user
                or not fresh_user.get("is_subscribed")
                or fresh_user.get("consent_status") != "granted"
                or fresh_user.get("account_status") != "active"
            ):
                self.repo.upsert_delivery(
                    {
                        "broadcast_id": broadcast_id,
                        "user_id": user_id,
                        "language_used": recipient.get("preferred_language", "en"),
                        "status": DeliveryStatus.SKIPPED_OPT_OUT.value,
                    }
                )
                continue

            lang = fresh_user.get("preferred_language", "en")
            text = broadcast["content_am"] if lang == "am" else broadcast["content_en"]

            try:
                msg_id = await self._send_with_retry(
                    bot,
                    chat_id=fresh_user["telegram_user_id"],
                    text=text,
                    buttons=broadcast.get("buttons") or [],
                    language=lang,
                    media_asset=media_asset,
                )
                self.repo.upsert_delivery(
                    {
                        "broadcast_id": broadcast_id,
                        "user_id": user_id,
                        "language_used": lang,
                        "status": DeliveryStatus.SENT.value,
                        "telegram_message_id": msg_id,
                        "attempt_count": (existing_delivery or {}).get("attempt_count", 0) + 1,
                        "sent_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
                sent_count += 1
                # Respect Telegram ~30 msg/sec global limit
                await asyncio.sleep(0.04)
            except TelegramForbiddenError as exc:
                # User blocked the bot -> auto opt-out
                self.user_repo.update_user(user_id, {"is_subscribed": False})
                self.repo.upsert_delivery(
                    {
                        "broadcast_id": broadcast_id,
                        "user_id": user_id,
                        "language_used": lang,
                        "status": DeliveryStatus.FAILED.value,
                        "error_code": "bot_blocked",
                        "error_message": str(exc),
                        "attempt_count": (existing_delivery or {}).get("attempt_count", 0) + 1,
                    }
                )
                failed_count += 1
            except Exception as exc:
                logger.exception("Failed delivering broadcast %s to user %s", broadcast_id, user_id)
                self.repo.upsert_delivery(
                    {
                        "broadcast_id": broadcast_id,
                        "user_id": user_id,
                        "language_used": lang,
                        "status": DeliveryStatus.FAILED.value,
                        "error_code": type(exc).__name__,
                        "error_message": str(exc)[:500],
                        "attempt_count": (existing_delivery or {}).get("attempt_count", 0) + 1,
                    }
                )
                failed_count += 1

        final_bc = self.repo.get_broadcast(broadcast_id)
        final_status = (
            BroadcastStatus.CANCELLED.value
            if final_bc and final_bc.get("status") == BroadcastStatus.CANCELLED.value
            else BroadcastStatus.COMPLETED.value
        )
        return self.repo.update_broadcast(
            broadcast_id,
            {
                "status": final_status,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "sent_count": sent_count,
                "failed_count": failed_count,
            },
        ) or {}

    async def _send_with_retry(self, bot: Bot, **kwargs: Any) -> int:
        try:
            return await self.send_single_message(bot, **kwargs)
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after + 0.5)
            return await self.send_single_message(bot, **kwargs)
