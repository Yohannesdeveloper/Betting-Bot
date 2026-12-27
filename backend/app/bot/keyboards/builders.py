from typing import Any

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)


def language_selection_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="English", callback_data="lang:en"),
                InlineKeyboardButton(text="አማርኛ (Amharic)", callback_data="lang:am"),
            ]
        ]
    )


def consent_keyboard(agree_label: str, decline_label: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=agree_label, callback_data="consent:agree"),
                InlineKeyboardButton(text=decline_label, callback_data="consent:decline"),
            ]
        ]
    )


def privacy_keyboard(delete_label: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=delete_label, callback_data="privacy:delete_request")]
        ]
    )


def optional_phone_keyboard(share_label: str, skip_label: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=share_label, request_contact=True)],
            [KeyboardButton(text=skip_label)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def build_dynamic_inline_keyboard(items: list[dict[str, Any]], language: str, has_consent: bool) -> InlineKeyboardMarkup | None:
    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        if item.get("requires_consent") and not has_consent:
            continue
        label = item["label_am"] if language == "am" else item["label_en"]
        action_type = item.get("action_type")
        action_value = item.get("action_value", "")
        if action_type == "url" and action_value.startswith(("http://", "https://")):
            rows.append([InlineKeyboardButton(text=label, url=action_value)])
        elif action_type == "web_app" and action_value.startswith("https://"):
            rows.append([InlineKeyboardButton(text=label, web_app=WebAppInfo(url=action_value))])
        elif action_type == "command":
            rows.append([InlineKeyboardButton(text=label, callback_data=f"cmd:{action_value}")])
        elif action_type == "callback":
            rows.append([InlineKeyboardButton(text=label, callback_data=action_value)])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


def build_dynamic_reply_keyboard(items: list[dict[str, Any]], language: str) -> ReplyKeyboardMarkup | None:
    if not items:
        return None
    buttons = [
        KeyboardButton(text=item["label_am"] if language == "am" else item["label_en"])
        for item in items
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
