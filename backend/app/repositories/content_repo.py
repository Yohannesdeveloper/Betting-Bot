from typing import Any
from supabase import Client


class ContentRepository:
    """Data access for bot_settings, bot_messages, menu_items, and translations."""

    def __init__(self, db: Client) -> None:
        self.db = db

    def get_settings(self) -> list[dict[str, Any]]:
        return self.db.table("bot_settings").select("*").order("key").execute().data or []

    def get_setting(self, key: str) -> Any:
        res = self.db.table("bot_settings").select("value").eq("key", key).limit(1).execute()
        return res.data[0]["value"] if res.data else None

    def upsert_setting(self, key: str, value: Any, description: str | None, updated_by: str) -> dict[str, Any]:
        payload: dict[str, Any] = {"key": key, "value": value, "updated_by": updated_by}
        if description is not None:
            payload["description"] = description
        res = self.db.table("bot_settings").upsert(payload, on_conflict="key").execute()
        return res.data[0]

    def get_messages(self, message_key: str | None = None) -> list[dict[str, Any]]:
        query = self.db.table("bot_messages").select("*")
        if message_key:
            query = query.eq("message_key", message_key)
        return query.order("message_key").execute().data or []

    def get_message(self, message_key: str, language: str) -> dict[str, Any] | None:
        res = (
            self.db.table("bot_messages")
            .select("*")
            .eq("message_key", message_key)
            .eq("language", language)
            .eq("is_active", True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def upsert_message(self, data: dict[str, Any]) -> dict[str, Any]:
        res = (
            self.db.table("bot_messages")
            .upsert(data, on_conflict="message_key,language")
            .execute()
        )
        return res.data[0]

    def delete_message(self, message_id: str) -> None:
        self.db.table("bot_messages").delete().eq("id", message_id).execute()

    def get_menu_items(self, menu_location: str | None = None, active_only: bool = False) -> list[dict[str, Any]]:
        query = self.db.table("menu_items").select("*")
        if menu_location:
            query = query.eq("menu_location", menu_location)
        if active_only:
            query = query.eq("is_active", True)
        return query.order("sort_order").execute().data or []

    def create_menu_item(self, data: dict[str, Any]) -> dict[str, Any]:
        return self.db.table("menu_items").insert(data).execute().data[0]

    def update_menu_item(self, item_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
        res = self.db.table("menu_items").update(data).eq("id", item_id).execute()
        return res.data[0] if res.data else None

    def delete_menu_item(self, item_id: str) -> None:
        self.db.table("menu_items").delete().eq("id", item_id).execute()

    def get_translations(self, namespace: str | None = None) -> list[dict[str, Any]]:
        query = self.db.table("translations").select("*")
        if namespace:
            query = query.eq("namespace", namespace)
        return query.order("key").execute().data or []

    def get_translation_text(self, namespace: str, key: str, language: str, default: str = "") -> str:
        res = (
            self.db.table("translations")
            .select("en_text, am_text")
            .eq("namespace", namespace)
            .eq("key", key)
            .limit(1)
            .execute()
        )
        if not res.data:
            return default
        row = res.data[0]
        return row["am_text"] if language == "am" else row["en_text"]

    def upsert_translation(self, data: dict[str, Any]) -> dict[str, Any]:
        res = (
            self.db.table("translations")
            .upsert(data, on_conflict="namespace,key")
            .execute()
        )
        return res.data[0]
