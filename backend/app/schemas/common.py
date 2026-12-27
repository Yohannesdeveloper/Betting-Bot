from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from app.models.enums import AccountStatus, AdminRole, BroadcastStatus, LanguageCode, ReportFormat, ReportType


class AdminProfileOut(BaseModel):
    id: str
    email: str
    full_name: str = ""
    role: AdminRole
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime | None = None


class AdminCreateIn(BaseModel):
    email: str
    full_name: str = ""
    role: AdminRole = AdminRole.VIEWER


class AdminUpdateIn(BaseModel):
    full_name: str | None = None
    role: AdminRole | None = None
    is_active: bool | None = None


class TelegramUserOut(BaseModel):
    id: str
    telegram_user_id: int
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    phone_number: str | None = None
    preferred_language: LanguageCode = LanguageCode.EN
    is_subscribed: bool = False
    consent_status: str = "pending"
    account_status: AccountStatus = AccountStatus.ACTIVE
    registered_at: datetime | None = None
    last_interaction_at: datetime | None = None


class UserStatusUpdateIn(BaseModel):
    account_status: AccountStatus
    reason: str | None = None


class BotSettingUpdateIn(BaseModel):
    key: str
    value: Any
    description: str | None = None


class BotMessageUpsertIn(BaseModel):
    message_key: str = Field(..., min_length=1, max_length=100)
    language: LanguageCode
    content_text: str = Field(..., min_length=1)
    parse_mode: str = "HTML"
    media_asset_id: str | None = None
    is_active: bool = True


class MenuItemIn(BaseModel):
    menu_location: str
    label_en: str
    label_am: str
    action_type: str
    action_value: str
    sort_order: int = 0
    is_active: bool = True
    requires_consent: bool = True


class TranslationIn(BaseModel):
    namespace: str = "bot"
    key: str
    en_text: str
    am_text: str
    description: str | None = None


class TemplateIn(BaseModel):
    name: str
    category: str = "general"
    title_en: str
    body_en: str
    title_am: str
    body_am: str
    media_asset_id: str | None = None
    buttons: list[dict[str, Any]] = Field(default_factory=list)


class BroadcastCreateIn(BaseModel):
    title: str
    template_id: str | None = None
    content_en: str
    content_am: str
    media_asset_id: str | None = None
    buttons: list[dict[str, Any]] = Field(default_factory=list)
    target_audience: dict[str, Any] = Field(
        default_factory=lambda: {"languages": ["en", "am"], "subscribed_only": True}
    )
    scheduled_at: datetime | None = None


class BroadcastScheduleIn(BaseModel):
    scheduled_at: datetime


class BroadcastPreviewIn(BaseModel):
    telegram_user_id: int
    language: LanguageCode = LanguageCode.EN


class IntegrationUpdateIn(BaseModel):
    provider_key: str
    display_name: str
    base_url: str = ""
    is_enabled: bool = False
    compliance_verified: bool = False
    config: dict[str, Any] = Field(default_factory=dict)


class ReportExportIn(BaseModel):
    report_type: ReportType
    format: ReportFormat = ReportFormat.XLSX
    date_from: datetime | None = None
    date_to: datetime | None = None
    period: str | None = None  # daily | weekly | monthly | custom


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
