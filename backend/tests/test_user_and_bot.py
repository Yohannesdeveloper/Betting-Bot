from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import pytest

from app.bot.handlers.commands import (
    handle_help,
    handle_language_callback,
    handle_privacy,
    handle_start,
    handle_subscribe,
    handle_support,
    handle_unsubscribe,
)
from app.services.user_service import UserService


class FakeUserRepo:
    def __init__(self):
        self.users_by_tg = {}
        self.users_by_id = {}
        self.consents = []

    def get_by_telegram_id(self, tg_id: int):
        return self.users_by_tg.get(tg_id)

    def get_by_id(self, user_id: str):
        return self.users_by_id.get(user_id)

    def upsert_telegram_user(self, payload: dict):
        tg_id = payload["telegram_user_id"]
        existing = self.users_by_tg.get(tg_id)
        if existing:
            existing.update(payload)
            return existing
        row = {"id": f"u-{tg_id}", **payload}
        self.users_by_tg[tg_id] = row
        self.users_by_id[row["id"]] = row
        return row

    def update_user(self, user_id: str, fields: dict):
        row = self.users_by_id.get(user_id)
        if not row:
            return None
        row.update(fields)
        return row

    def log_consent(self, user_id: str, consent_type: str, status: str, source: str, notes=None):
        entry = {"user_id": user_id, "consent_type": consent_type, "status": status, "source": source}
        self.consents.append(entry)
        return entry


def test_user_registration_prevents_duplicates():
    repo = FakeUserRepo()
    audit = MagicMock()
    service = UserService(repo, audit)

    u1, is_new_1 = service.register_or_touch(
        telegram_user_id=1001, username="alice", first_name="Alice", last_name=None
    )
    u2, is_new_2 = service.register_or_touch(
        telegram_user_id=1001, username="alice_updated", first_name="Alice", last_name="B"
    )
    assert is_new_1 is True
    assert is_new_2 is False
    assert u1["id"] == u2["id"]
    assert len(repo.users_by_tg) == 1


def test_language_subscription_and_anonymization():
    repo = FakeUserRepo()
    audit = MagicMock()
    service = UserService(repo, audit)
    user, _ = service.register_or_touch(telegram_user_id=2002, username="bob", first_name="Bob", last_name="T")
    service.grant_consent(user["id"])
    service.set_language(user["id"], "am")
    assert repo.get_by_id(user["id"])["preferred_language"] == "am"

    service.set_subscription(user["id"], False)
    assert repo.get_by_id(user["id"])["is_subscribed"] is False

    service.anonymize_user(user["id"], admin_id="admin-1")
    scrubbed = repo.get_by_id(user["id"])
    assert scrubbed["username"] is None
    assert scrubbed["first_name"] == "Deleted"
    assert scrubbed["account_status"] == "anonymized"


@pytest.mark.asyncio
async def test_bot_command_handlers():
    repo = FakeUserRepo()
    audit = MagicMock()
    service = UserService(repo, audit)

    content_repo = MagicMock()
    content_repo.get_setting.return_value = "en"
    content_repo.get_translation_text.side_effect = lambda ns, key, lang, default="": default
    content_repo.get_message.side_effect = lambda key, lang: {"content_text": f"{key}:{lang}"}
    content_repo.get_menu_items.return_value = []

    msg = MagicMock()
    msg.from_user = SimpleNamespace(id=3003, username="tguser", first_name="TG", last_name=None)
    msg.answer = AsyncMock()

    await handle_start(msg, service, content_repo)
    assert msg.answer.await_count == 1

    # Grant consent and switch language via callback
    user = repo.get_by_telegram_id(3003)
    service.grant_consent(user["id"])

    cb = MagicMock()
    cb.data = "lang:am"
    cb.from_user = msg.from_user
    cb.message = msg
    cb.answer = AsyncMock()
    await handle_language_callback(cb, repo, service, content_repo)
    assert repo.get_by_telegram_id(3003)["preferred_language"] == "am"

    await handle_help(msg, repo, content_repo)
    await handle_support(msg, repo, content_repo)
    await handle_privacy(msg, repo, content_repo)
    await handle_unsubscribe(msg, repo, service, content_repo)
    assert repo.get_by_telegram_id(3003)["is_subscribed"] is False
    await handle_subscribe(msg, repo, service, content_repo)
    assert repo.get_by_telegram_id(3003)["is_subscribed"] is True
