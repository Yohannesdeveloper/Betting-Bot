from datetime import datetime, timezone
from typing import Any
from supabase import Client


class BroadcastRepository:
    """Data access for message_templates, broadcasts, and broadcast_deliveries."""

    def __init__(self, db: Client) -> None:
        self.db = db

    def list_templates(self) -> list[dict[str, Any]]:
        return self.db.table("message_templates").select("*").order("created_at", desc=True).execute().data or []

    def get_template(self, template_id: str) -> dict[str, Any] | None:
        res = self.db.table("message_templates").select("*").eq("id", template_id).limit(1).execute()
        return res.data[0] if res.data else None

    def create_template(self, data: dict[str, Any]) -> dict[str, Any]:
        return self.db.table("message_templates").insert(data).execute().data[0]

    def update_template(self, template_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
        res = self.db.table("message_templates").update(data).eq("id", template_id).execute()
        return res.data[0] if res.data else None

    def delete_template(self, template_id: str) -> None:
        self.db.table("message_templates").delete().eq("id", template_id).execute()

    def list_broadcasts(self, status: str | None = None) -> list[dict[str, Any]]:
        query = self.db.table("broadcasts").select("*")
        if status:
            query = query.eq("status", status)
        return query.order("created_at", desc=True).execute().data or []

    def get_broadcast(self, broadcast_id: str) -> dict[str, Any] | None:
        res = self.db.table("broadcasts").select("*").eq("id", broadcast_id).limit(1).execute()
        return res.data[0] if res.data else None

    def create_broadcast(self, data: dict[str, Any]) -> dict[str, Any]:
        return self.db.table("broadcasts").insert(data).execute().data[0]

    def update_broadcast(self, broadcast_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
        res = self.db.table("broadcasts").update(data).eq("id", broadcast_id).execute()
        return res.data[0] if res.data else None

    def delete_broadcast(self, broadcast_id: str) -> None:
        self.db.table("broadcasts").delete().eq("id", broadcast_id).execute()

    def get_due_broadcasts(self) -> list[dict[str, Any]]:
        now_iso = datetime.now(timezone.utc).isoformat()
        res = (
            self.db.table("broadcasts")
            .select("*")
            .eq("status", "scheduled")
            .lte("scheduled_at", now_iso)
            .order("scheduled_at")
            .execute()
        )
        return res.data or []

    def get_delivery(self, broadcast_id: str, user_id: str) -> dict[str, Any] | None:
        res = (
            self.db.table("broadcast_deliveries")
            .select("*")
            .eq("broadcast_id", broadcast_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def upsert_delivery(self, data: dict[str, Any]) -> dict[str, Any]:
        res = (
            self.db.table("broadcast_deliveries")
            .upsert(data, on_conflict="broadcast_id,user_id")
            .execute()
        )
        return res.data[0]

    def list_deliveries(self, broadcast_id: str) -> list[dict[str, Any]]:
        return (
            self.db.table("broadcast_deliveries")
            .select("*")
            .eq("broadcast_id", broadcast_id)
            .order("created_at", desc=True)
            .execute()
            .data
            or []
        )
