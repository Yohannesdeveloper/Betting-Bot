from datetime import datetime, timezone
from typing import Any

from supabase import Client


class UserRepository:
    """Data access for telegram_users and user_consents."""

    def __init__(self, db: Client) -> None:
        self.db = db

    def get_by_telegram_id(self, telegram_user_id: int) -> dict[str, Any] | None:
        res = (
            self.db.table("telegram_users")
            .select("*")
            .eq("telegram_user_id", telegram_user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        res = self.db.table("telegram_users").select("*").eq("id", user_id).limit(1).execute()
        return res.data[0] if res.data else None

    def upsert_telegram_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Insert or update by telegram_user_id to prevent duplicate registrations."""
        now_iso = datetime.now(timezone.utc).isoformat()
        data = {**payload, "last_interaction_at": now_iso}
        res = (
            self.db.table("telegram_users")
            .upsert(data, on_conflict="telegram_user_id")
            .execute()
        )
        return res.data[0]

    def update_user(self, user_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        res = self.db.table("telegram_users").update(fields).eq("id", user_id).execute()
        return res.data[0] if res.data else None

    def log_consent(
        self,
        user_id: str,
        consent_type: str,
        status: str,
        source: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        res = (
            self.db.table("user_consents")
            .insert(
                {
                    "user_id": user_id,
                    "consent_type": consent_type,
                    "status": status,
                    "source": source,
                    "notes": notes,
                }
            )
            .execute()
        )
        return res.data[0]

    def list_users(
        self,
        *,
        search: str | None = None,
        language: str | None = None,
        is_subscribed: bool | None = None,
        account_status: str | None = None,
        consent_status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        query = self.db.table("telegram_users").select("*", count="exact")
        if search:
            query = query.or_(
                f"username.ilike.%{search}%,first_name.ilike.%{search}%,last_name.ilike.%{search}%"
            )
        if language:
            query = query.eq("preferred_language", language)
        if is_subscribed is not None:
            query = query.eq("is_subscribed", is_subscribed)
        if account_status:
            query = query.eq("account_status", account_status)
        if consent_status:
            query = query.eq("consent_status", consent_status)

        start = (page - 1) * page_size
        end = start + page_size - 1
        res = query.order("registered_at", desc=True).range(start, end).execute()
        return res.data or [], res.count or 0

    def list_eligible_broadcast_recipients(
        self, languages: list[str] | None = None, subscribed_only: bool = True
    ) -> list[dict[str, Any]]:
        query = (
            self.db.table("telegram_users")
            .select("id, telegram_user_id, preferred_language, is_subscribed, consent_status, account_status")
            .eq("account_status", "active")
            .eq("consent_status", "granted")
        )
        if subscribed_only:
            query = query.eq("is_subscribed", True)
        if languages:
            query = query.in_("preferred_language", languages)
        res = query.execute()
        return res.data or []
