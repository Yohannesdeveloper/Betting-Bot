export type AdminRole = "super_admin" | "admin" | "editor" | "viewer";

export interface TelegramUser {
  id: string;
  telegram_user_id: number;
  username: string | null;
  first_name: string | null;
  last_name: string | null;
  phone_number: string | null;
  preferred_language: "en" | "am";
  is_subscribed: boolean;
  consent_status: "pending" | "granted" | "revoked";
  account_status: "active" | "suspended" | "deletion_requested" | "anonymized";
  registered_at: string;
  last_interaction_at: string;
}

export interface PaginatedUsers {
  items: TelegramUser[];
  total: number;
  page: number;
  page_size: number;
}

export interface AnalyticsOverview {
  internal_metrics: {
    total_registered_users: number;
    new_users_today: number;
    new_users_this_week: number;
    new_users_this_month: number;
    daily_active_users: number;
    monthly_active_users: number;
    active_subscriptions: number;
    unsubscribed_users: number;
    messages_sent: number;
    successful_deliveries: number;
    failed_deliveries: number;
    language_distribution: { language: string; code: string; count: number }[];
  };
  external_verified_metrics: {
    status: string;
    note: string;
  };
  system_health: {
    database: string;
    checked_at: string;
  };
}
