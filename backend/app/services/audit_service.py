from typing import Any
from supabase import Client


class AuditService:
    """Writes immutable audit log entries for security and compliance tracking."""

    def __init__(self, db: Client) -> None:
        self.db = db

    def log(
        self,
        *,
        actor_type: str,
        actor_id: str | None,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> None:
        self.db.table("audit_logs").insert(
            {
                "actor_type": actor_type,
                "actor_id": actor_id,
                "action": action,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "metadata": metadata or {},
                "ip_address": ip_address,
            }
        ).execute()
