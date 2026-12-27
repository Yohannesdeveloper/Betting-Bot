from enum import StrEnum


class AdminRole(StrEnum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class LanguageCode(StrEnum):
    EN = "en"
    AM = "am"


class ConsentStatus(StrEnum):
    PENDING = "pending"
    GRANTED = "granted"
    REVOKED = "revoked"


class AccountStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DELETION_REQUESTED = "deletion_requested"
    ANONYMIZED = "anonymized"


class BroadcastStatus(StrEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED_OPT_OUT = "skipped_opt_out"


class ReportType(StrEnum):
    USER_REGISTRATION = "user_registration"
    USER_ACTIVITY = "user_activity"
    SUBSCRIPTIONS = "subscriptions"
    MESSAGE_DELIVERY = "message_delivery"
    VERIFIED_INTEGRATIONS = "verified_integrations"


class ReportFormat(StrEnum):
    XLSX = "xlsx"
    CSV = "csv"
