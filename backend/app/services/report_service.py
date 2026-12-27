from datetime import datetime, timedelta, timezone
from typing import Any

from supabase import Client

from app.models.enums import ReportFormat, ReportType
from app.utils.excel_export import generate_csv_report, generate_excel_report


class ReportService:
    """Generates Excel (.xlsx) and CSV reports from real Supabase data."""

    def __init__(self, db: Client) -> None:
        self.db = db

    def resolve_range(
        self, period: str | None, date_from: datetime | None, date_to: datetime | None
    ) -> tuple[datetime | None, datetime | None]:
        now = datetime.now(timezone.utc)
        if period == "daily":
            return now - timedelta(days=1), now
        if period == "weekly":
            return now - timedelta(days=7), now
        if period == "monthly":
            return now - timedelta(days=30), now
        return date_from, date_to

    def build_report(
        self,
        *,
        report_type: ReportType,
        fmt: ReportFormat,
        period: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[bytes, str, str]:
        start_dt, end_dt = self.resolve_range(period, date_from, date_to)

        if report_type == ReportType.USER_REGISTRATION:
            title = "User Registration Report"
            headers = ["Internal ID", "Telegram ID", "Username", "First Name", "Language", "Subscribed", "Consent", "Status", "Registered At"]
            query = self.db.table("telegram_users").select("*")
            if start_dt:
                query = query.gte("registered_at", start_dt.isoformat())
            if end_dt:
                query = query.lte("registered_at", end_dt.isoformat())
            data = query.order("registered_at", desc=True).execute().data or []
            rows = [
                [
                    r["id"],
                    r["telegram_user_id"],
                    r.get("username") or "",
                    r.get("first_name") or "",
                    r.get("preferred_language", "en"),
                    "Yes" if r.get("is_subscribed") else "No",
                    r.get("consent_status", ""),
                    r.get("account_status", ""),
                    r.get("registered_at", ""),
                ]
                for r in data
            ]
            summary = {"Total Users": len(rows), "Subscribed": sum(1 for r in data if r.get("is_subscribed"))}

        elif report_type == ReportType.USER_ACTIVITY:
            title = "User Activity Report"
            headers = ["Internal ID", "Telegram ID", "Username", "Language", "Account Status", "Last Interaction"]
            query = self.db.table("telegram_users").select("*")
            if start_dt:
                query = query.gte("last_interaction_at", start_dt.isoformat())
            if end_dt:
                query = query.lte("last_interaction_at", end_dt.isoformat())
            data = query.order("last_interaction_at", desc=True).execute().data or []
            rows = [
                [r["id"], r["telegram_user_id"], r.get("username") or "", r.get("preferred_language", "en"), r.get("account_status", ""), r.get("last_interaction_at", "")]
                for r in data
            ]
            summary = {"Active Users in Range": len(rows)}

        elif report_type == ReportType.SUBSCRIPTIONS:
            title = "Subscription & Consent Report"
            headers = ["Consent ID", "User ID", "Consent Type", "Status", "Source", "Recorded At"]
            query = self.db.table("user_consents").select("*")
            if start_dt:
                query = query.gte("recorded_at", start_dt.isoformat())
            if end_dt:
                query = query.lte("recorded_at", end_dt.isoformat())
            data = query.order("recorded_at", desc=True).execute().data or []
            rows = [
                [r["id"], r["user_id"], r["consent_type"], r["status"], r["source"], r["recorded_at"]]
                for r in data
            ]
            summary = {
                "Total Events": len(rows),
                "Granted": sum(1 for r in data if r["status"] == "granted"),
                "Revoked": sum(1 for r in data if r["status"] == "revoked"),
            }

        elif report_type == ReportType.MESSAGE_DELIVERY:
            title = "Message Delivery Report"
            headers = ["Delivery ID", "Broadcast ID", "User ID", "Language", "Status", "Attempts", "Error Code", "Sent At"]
            query = self.db.table("broadcast_deliveries").select("*")
            if start_dt:
                query = query.gte("created_at", start_dt.isoformat())
            if end_dt:
                query = query.lte("created_at", end_dt.isoformat())
            data = query.order("created_at", desc=True).execute().data or []
            rows = [
                [r["id"], r["broadcast_id"], r["user_id"], r["language_used"], r["status"], r["attempt_count"], r.get("error_code") or "", r.get("sent_at") or ""]
                for r in data
            ]
            summary = {
                "Total Deliveries": len(rows),
                "Sent": sum(1 for r in data if r["status"] == "sent"),
                "Failed": sum(1 for r in data if r["status"] == "failed"),
                "Skipped Opt-Out": sum(1 for r in data if r["status"] == "skipped_opt_out"),
            }

        else:  # VERIFIED_INTEGRATIONS
            title = "Verified External Integrations Report"
            headers = ["Provider Key", "Display Name", "Base URL", "Enabled", "Compliance Verified", "Updated At"]
            data = self.db.table("integration_settings").select("*").eq("compliance_verified", True).execute().data or []
            rows = [
                [r["provider_key"], r["display_name"], r["base_url"], "Yes" if r["is_enabled"] else "No", "Yes" if r["compliance_verified"] else "No", r["updated_at"]]
                for r in data
            ]
            summary = {"Verified Providers": len(rows)}

        filename_base = f"{report_type.value}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        if fmt == ReportFormat.CSV:
            return generate_csv_report(headers=headers, rows=rows), f"{filename_base}.csv", "text/csv"

        xlsx_bytes = generate_excel_report(title=title, headers=headers, rows=rows, summary_stats=summary)
        return (
            xlsx_bytes,
            f"{filename_base}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
