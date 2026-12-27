from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from supabase import Client


class AnalyticsService:
    """Computes real-time analytics from Supabase tables with strict internal vs external separation."""

    def __init__(self, db: Client) -> None:
        self.db = db

    def get_overview(self, date_from: datetime | None = None, date_to: datetime | None = None) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_week = start_today - timedelta(days=7)
        start_month = start_today - timedelta(days=30)

        users = self.db.table("telegram_users").select(
            "id, preferred_language, is_subscribed, consent_status, account_status, registered_at, last_interaction_at"
        ).execute().data or []

        total_users = len(users)
        new_today = 0
        new_week = 0
        new_month = 0
        dau = 0
        mau = 0
        active_subscriptions = 0
        unsubscribed_users = 0
        lang_counts: Counter[str] = Counter()

        for u in users:
            reg = datetime.fromisoformat(u["registered_at"].replace("Z", "+00:00")) if u.get("registered_at") else None
            seen = datetime.fromisoformat(u["last_interaction_at"].replace("Z", "+00:00")) if u.get("last_interaction_at") else None

            if reg:
                if reg >= start_today:
                    new_today += 1
                if reg >= start_week:
                    new_week += 1
                if reg >= start_month:
                    new_month += 1
            if seen:
                if seen >= start_today:
                    dau += 1
                if seen >= start_month:
                    mau += 1

            if u.get("account_status") == "active":
                if u.get("is_subscribed"):
                    active_subscriptions += 1
                else:
                    unsubscribed_users += 1

            lang_counts[u.get("preferred_language", "en")] += 1

        deliveries_query = self.db.table("broadcast_deliveries").select("status, created_at")
        if date_from:
            deliveries_query = deliveries_query.gte("created_at", date_from.isoformat())
        if date_to:
            deliveries_query = deliveries_query.lte("created_at", date_to.isoformat())
        deliveries = deliveries_query.execute().data or []

        messages_sent = len(deliveries)
        successful_deliveries = sum(1 for d in deliveries if d.get("status") == "sent")
        failed_deliveries = sum(1 for d in deliveries if d.get("status") == "failed")

        return {
            "internal_metrics": {
                "total_registered_users": total_users,
                "new_users_today": new_today,
                "new_users_this_week": new_week,
                "new_users_this_month": new_month,
                "daily_active_users": dau,
                "monthly_active_users": mau,
                "active_subscriptions": active_subscriptions,
                "unsubscribed_users": unsubscribed_users,
                "messages_sent": messages_sent,
                "successful_deliveries": successful_deliveries,
                "failed_deliveries": failed_deliveries,
                "language_distribution": [
                    {"language": "English", "code": "en", "count": lang_counts.get("en", 0)},
                    {"language": "Amharic", "code": "am", "count": lang_counts.get("am", 0)},
                ],
            },
            "external_verified_metrics": {
                "status": "pending_verification",
                "note": "External conversion metrics are not fabricated and remain disabled until official API integration is verified.",
            },
            "system_health": {
                "database": "healthy",
                "checked_at": now.isoformat(),
            },
        }

    def get_user_growth(self, days: int = 30) -> list[dict[str, Any]]:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        rows = (
            self.db.table("telegram_users")
            .select("registered_at")
            .gte("registered_at", cutoff)
            .order("registered_at")
            .execute()
            .data
            or []
        )
        counts: Counter[str] = Counter()
        for r in rows:
            day = r["registered_at"][:10]
            counts[day] += 1
        return [{"date": day, "new_users": count} for day, count in sorted(counts.items())]
