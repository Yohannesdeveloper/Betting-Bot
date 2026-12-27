from typing import Any

from app.models.enums import AccountStatus, ConsentStatus
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService


class UserService:
    """Consent-based user registration, language switching, subscriptions, and anonymization."""

    def __init__(self, repo: UserRepository, audit: AuditService) -> None:
        self.repo = repo
        self.audit = audit

    def register_or_touch(
        self,
        *,
        telegram_user_id: int,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
        preferred_language: str = "en",
    ) -> tuple[dict[str, Any], bool]:
        """Upsert user without creating duplicates. Returns (user_row, is_new)."""
        existing = self.repo.get_by_telegram_id(telegram_user_id)
        payload: dict[str, Any] = {
            "telegram_user_id": telegram_user_id,
            "username": username,
            "first_name": first_name,
            "last_name": last_name,
        }
        if not existing:
            payload["preferred_language"] = preferred_language
            payload["consent_status"] = ConsentStatus.PENDING.value
            payload["is_subscribed"] = False
            payload["account_status"] = AccountStatus.ACTIVE.value
        user = self.repo.upsert_telegram_user(payload)
        return user, existing is None

    def grant_consent(self, user_id: str, source: str = "inline_button") -> dict[str, Any] | None:
        updated = self.repo.update_user(
            user_id,
            {
                "consent_status": ConsentStatus.GRANTED.value,
                "is_subscribed": True,
                "account_status": AccountStatus.ACTIVE.value,
            },
        )
        if updated:
            self.repo.log_consent(user_id, "registration", "granted", source)
            self.repo.log_consent(user_id, "marketing_broadcast", "granted", source)
        return updated

    def decline_consent(self, user_id: str, source: str = "inline_button") -> dict[str, Any] | None:
        updated = self.repo.update_user(
            user_id,
            {
                "consent_status": ConsentStatus.REVOKED.value,
                "is_subscribed": False,
            },
        )
        if updated:
            self.repo.log_consent(user_id, "registration", "revoked", source)
        return updated

    def set_language(self, user_id: str, language: str) -> dict[str, Any] | None:
        return self.repo.update_user(user_id, {"preferred_language": language})

    def set_subscription(self, user_id: str, subscribed: bool, source: str = "bot_command") -> dict[str, Any] | None:
        updated = self.repo.update_user(user_id, {"is_subscribed": subscribed})
        if updated:
            self.repo.log_consent(
                user_id,
                "marketing_broadcast",
                "granted" if subscribed else "revoked",
                source,
            )
        return updated

    def save_optional_phone(self, user_id: str, phone_number: str) -> dict[str, Any] | None:
        updated = self.repo.update_user(user_id, {"phone_number": phone_number})
        if updated:
            self.repo.log_consent(user_id, "phone_collection", "granted", "contact_share")
        return updated

    def request_deletion(self, user_id: str, source: str = "inline_button") -> dict[str, Any] | None:
        updated = self.repo.update_user(
            user_id,
            {
                "account_status": AccountStatus.DELETION_REQUESTED.value,
                "is_subscribed": False,
            },
        )
        if updated:
            self.repo.log_consent(user_id, "data_deletion", "requested", source)
        return updated

    def anonymize_user(self, user_id: str, admin_id: str, ip_address: str | None = None) -> dict[str, Any] | None:
        """Process authorized data deletion request by scrubbing PII."""
        updated = self.repo.update_user(
            user_id,
            {
                "username": None,
                "first_name": "Deleted",
                "last_name": None,
                "phone_number": None,
                "is_subscribed": False,
                "consent_status": ConsentStatus.REVOKED.value,
                "account_status": AccountStatus.ANONYMIZED.value,
            },
        )
        if updated:
            self.repo.log_consent(user_id, "data_deletion", "completed", "admin_action")
            self.audit.log(
                actor_type="admin",
                actor_id=admin_id,
                action="user.anonymize",
                resource_type="telegram_users",
                resource_id=user_id,
                ip_address=ip_address,
            )
        return updated
