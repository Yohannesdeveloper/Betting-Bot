from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.builders import (
    build_dynamic_inline_keyboard,
    build_dynamic_reply_keyboard,
    consent_keyboard,
    language_selection_keyboard,
    optional_phone_keyboard,
    privacy_keyboard,
)
from app.repositories.content_repo import ContentRepository
from app.repositories.user_repo import UserRepository
from app.services.user_service import UserService

router = Router()


async def _send_welcome(
    target: Message,
    user: dict[str, Any],
    content_repo: ContentRepository,
) -> None:
    lang = user.get("preferred_language", "en")
    has_consent = user.get("consent_status") == "granted"
    welcome_msg = content_repo.get_message("welcome", lang) or content_repo.get_message("welcome", "en")
    text = welcome_msg["content_text"] if welcome_msg else "Welcome!"

    inline_items = content_repo.get_menu_items("welcome_inline", active_only=True)
    reply_items = content_repo.get_menu_items("main_reply", active_only=True)
    inline_kb = build_dynamic_inline_keyboard(inline_items, lang, has_consent)
    reply_kb = build_dynamic_reply_keyboard(reply_items, lang)

    media_asset_id = welcome_msg.get("media_asset_id") if welcome_msg else None
    if media_asset_id:
        asset_res = content_repo.db.table("media_assets").select("*").eq("id", media_asset_id).limit(1).execute()
        if asset_res.data:
            asset = asset_res.data[0]
            ref = asset.get("telegram_file_id") or asset.get("public_url")
            if asset.get("media_type") == "image" and ref:
                await target.answer_photo(photo=ref, caption=text, reply_markup=inline_kb)
                if reply_kb:
                    await target.answer("Menu", reply_markup=reply_kb)
                return
            if asset.get("media_type") == "video" and ref:
                await target.answer_video(video=ref, caption=text, reply_markup=inline_kb)
                if reply_kb:
                    await target.answer("Menu", reply_markup=reply_kb)
                return

    await target.answer(text, reply_markup=inline_kb or reply_kb)


@router.message(CommandStart())
async def handle_start(
    message: Message,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    tg_user = message.from_user
    if not tg_user:
        return
    default_lang = content_repo.get_setting("default_language") or "en"
    user, is_new = user_service.register_or_touch(
        telegram_user_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        last_name=tg_user.last_name,
        preferred_language=default_lang if default_lang in ("en", "am") else "en",
    )

    if is_new or user.get("consent_status") != "granted":
        prompt = content_repo.get_translation_text(
            "bot", "choose_language", user.get("preferred_language", "en"), "Please select your preferred language:"
        )
        await message.answer(prompt, reply_markup=language_selection_keyboard())
        return

    await _send_welcome(message, user, content_repo)


@router.message(Command("language"))
async def handle_language_cmd(message: Message, user_repo: UserRepository, content_repo: ContentRepository) -> None:
    tg_user = message.from_user
    if not tg_user:
        return
    user = user_repo.get_by_telegram_id(tg_user.id)
    lang = user.get("preferred_language", "en") if user else "en"
    prompt = content_repo.get_translation_text("bot", "choose_language", lang, "Please select your preferred language:")
    await message.answer(prompt, reply_markup=language_selection_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def handle_language_callback(
    callback: CallbackQuery,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not callback.from_user or not callback.message:
        return
    lang = callback.data.split(":", 1)[1]
    if lang not in ("en", "am"):
        await callback.answer("Unsupported language.")
        return

    user, _ = user_service.register_or_touch(
        telegram_user_id=callback.from_user.id,
        username=callback.from_user.username,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        preferred_language=lang,
    )
    user = user_service.set_language(user["id"], lang) or user
    updated_text = content_repo.get_translation_text("bot", "language_updated", lang, "Language updated.")
    await callback.answer(updated_text)

    if user.get("consent_status") != "granted":
        consent_text = content_repo.get_translation_text(
            "bot",
            "consent_prompt",
            lang,
            "Please confirm you meet the legal age requirement and agree to our Privacy Notice.",
        )
        agree_label = content_repo.get_translation_text("button", "agree_consent", lang, "I Agree & Continue")
        decline_label = content_repo.get_translation_text("button", "decline_consent", lang, "Decline")
        await callback.message.answer(consent_text, reply_markup=consent_keyboard(agree_label, decline_label))
        return

    await _send_welcome(callback.message, user, content_repo)


@router.callback_query(F.data == "consent:agree")
async def handle_consent_agree(
    callback: CallbackQuery,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not callback.from_user or not callback.message:
        return
    user = user_repo.get_by_telegram_id(callback.from_user.id)
    if not user:
        return
    user = user_service.grant_consent(user["id"], source="inline_button") or user
    await callback.answer("Consent recorded.")
    await _send_welcome(callback.message, user, content_repo)

    phone_enabled = content_repo.get_setting("phone_collection_enabled")
    if phone_enabled is True and not user.get("phone_number"):
        lang = user.get("preferred_language", "en")
        share_lbl = content_repo.get_translation_text("button", "share_phone", lang, "Share Phone (Optional)")
        skip_lbl = content_repo.get_translation_text("button", "skip_phone", lang, "Skip")
        await callback.message.answer(
            "Optional: share your phone number for personalized support, or tap Skip.",
            reply_markup=optional_phone_keyboard(share_lbl, skip_lbl),
        )


@router.callback_query(F.data == "consent:decline")
async def handle_consent_decline(
    callback: CallbackQuery,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not callback.from_user or not callback.message:
        return
    user = user_repo.get_by_telegram_id(callback.from_user.id)
    if user:
        user_service.decline_consent(user["id"], source="inline_button")
        lang = user.get("preferred_language", "en")
    else:
        lang = "en"
    msg = content_repo.get_translation_text(
        "bot", "consent_declined", lang, "You declined consent. Send /start anytime to retry."
    )
    await callback.answer()
    await callback.message.answer(msg)


@router.message(F.contact)
async def handle_contact_share(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not message.from_user or not message.contact:
        return
    if message.contact.user_id != message.from_user.id:
        return
    user = user_repo.get_by_telegram_id(message.from_user.id)
    if not user or user.get("consent_status") != "granted":
        return
    user_service.save_optional_phone(user["id"], message.contact.phone_number)
    await _send_welcome(message, user, content_repo)


@router.message(Command("help"))
async def handle_help(message: Message, user_repo: UserRepository, content_repo: ContentRepository) -> None:
    lang = _resolve_lang(message, user_repo)
    msg = content_repo.get_message("help", lang) or content_repo.get_message("help", "en")
    await message.answer(msg["content_text"] if msg else "Help information.")


@router.message(Command("support"))
async def handle_support(message: Message, user_repo: UserRepository, content_repo: ContentRepository) -> None:
    lang = _resolve_lang(message, user_repo)
    msg = content_repo.get_message("support", lang) or content_repo.get_message("support", "en")
    await message.answer(msg["content_text"] if msg else "Support information.")


@router.message(Command("privacy"))
async def handle_privacy(message: Message, user_repo: UserRepository, content_repo: ContentRepository) -> None:
    lang = _resolve_lang(message, user_repo)
    msg = content_repo.get_message("privacy", lang) or content_repo.get_message("privacy", "en")
    delete_lbl = content_repo.get_translation_text("button", "request_deletion", lang, "Request Data Deletion")
    await message.answer(
        msg["content_text"] if msg else "Privacy policy.",
        reply_markup=privacy_keyboard(delete_lbl),
    )


@router.callback_query(F.data == "privacy:delete_request")
async def handle_deletion_request(
    callback: CallbackQuery,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not callback.from_user or not callback.message:
        return
    user = user_repo.get_by_telegram_id(callback.from_user.id)
    lang = user.get("preferred_language", "en") if user else "en"
    if user:
        user_service.request_deletion(user["id"], source="inline_button")
    text = content_repo.get_translation_text(
        "bot", "deletion_requested", lang, "Your data deletion request has been recorded."
    )
    await callback.answer("Recorded")
    await callback.message.answer(text)


@router.message(Command("subscribe"))
async def handle_subscribe(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not message.from_user:
        return
    user = user_repo.get_by_telegram_id(message.from_user.id)
    if not user or user.get("consent_status") != "granted":
        await handle_start(message, user_service, content_repo)
        return
    user_service.set_subscription(user["id"], True, source="bot_command")
    lang = user.get("preferred_language", "en")
    msg = content_repo.get_message("subscribe_confirm", lang) or content_repo.get_message("subscribe_confirm", "en")
    await message.answer(msg["content_text"] if msg else "Subscribed.")


@router.message(Command("unsubscribe"))
async def handle_unsubscribe(
    message: Message,
    user_repo: UserRepository,
    user_service: UserService,
    content_repo: ContentRepository,
) -> None:
    if not message.from_user:
        return
    user = user_repo.get_by_telegram_id(message.from_user.id)
    if not user:
        return
    user_service.set_subscription(user["id"], False, source="bot_command")
    lang = user.get("preferred_language", "en")
    msg = content_repo.get_message("unsubscribe_confirm", lang) or content_repo.get_message("unsubscribe_confirm", "en")
    await message.answer(msg["content_text"] if msg else "Unsubscribed.")


@router.callback_query(F.data.startswith("cmd:"))
async def handle_command_callback(
    callback: CallbackQuery,
    user_repo: UserRepository,
    content_repo: ContentRepository,
) -> None:
    if not callback.from_user or not callback.message:
        return
    cmd = callback.data.split(":", 1)[1]
    user = user_repo.get_by_telegram_id(callback.from_user.id)
    lang = user.get("preferred_language", "en") if user else "en"
    await callback.answer()
    if cmd == "/language":
        prompt = content_repo.get_translation_text("bot", "choose_language", lang, "Please select your preferred language:")
        await callback.message.answer(prompt, reply_markup=language_selection_keyboard())
    elif cmd == "/help":
        msg = content_repo.get_message("help", lang) or content_repo.get_message("help", "en")
        await callback.message.answer(msg["content_text"] if msg else "Help")
    elif cmd == "/privacy":
        msg = content_repo.get_message("privacy", lang) or content_repo.get_message("privacy", "en")
        delete_lbl = content_repo.get_translation_text("button", "request_deletion", lang, "Request Data Deletion")
        await callback.message.answer(msg["content_text"] if msg else "Privacy", reply_markup=privacy_keyboard(delete_lbl))


@router.message()
async def handle_auto_reply(
    message: Message,
    user_repo: UserRepository,
    content_repo: ContentRepository,
) -> None:
    """Handle persistent reply keyboard labels and configurable auto-replies."""
    if not message.from_user or not message.text:
        return
    user = user_repo.get_by_telegram_id(message.from_user.id)
    if user:
        user_repo.upsert_telegram_user({"telegram_user_id": message.from_user.id})
    lang = user.get("preferred_language", "en") if user else "en"
    text_lower = message.text.strip().lower()

    if text_lower in ("help", "እገዛ"):
        await handle_help(message, user_repo, content_repo)
    elif text_lower in ("language", "ቋንቋ"):
        await handle_language_cmd(message, user_repo, content_repo)
    elif text_lower in ("support", "ድጋፍ"):
        await handle_support(message, user_repo, content_repo)
    elif text_lower in ("privacy", "ግላዊነት"):
        await handle_privacy(message, user_repo, content_repo)
    else:
        auto = content_repo.get_message(f"auto_reply_{text_lower}", lang) or content_repo.get_message("auto_reply_default", lang)
        if auto:
            await message.answer(auto["content_text"])


def _resolve_lang(message: Message, user_repo: UserRepository) -> str:
    if not message.from_user:
        return "en"
    user = user_repo.get_by_telegram_id(message.from_user.id)
    return user.get("preferred_language", "en") if user else "en"
