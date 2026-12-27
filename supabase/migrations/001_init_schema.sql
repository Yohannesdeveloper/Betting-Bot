-- 001_init_schema.sql
-- Core normalized PostgreSQL schema for Telegram Bot & Administration Dashboard

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Shared updated_at trigger function
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 1. admin_profiles (linked to Supabase Auth users)
CREATE TABLE IF NOT EXISTS public.admin_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL DEFAULT '',
    role TEXT NOT NULL DEFAULT 'viewer' CHECK (role IN ('super_admin', 'admin', 'editor', 'viewer')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_admin_profiles_role_active ON public.admin_profiles (role, is_active);
CREATE TRIGGER trg_admin_profiles_updated_at
    BEFORE UPDATE ON public.admin_profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 2. media_assets (uploaded banners, videos, documents in Supabase Storage)
CREATE TABLE IF NOT EXISTS public.media_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_name TEXT NOT NULL,
    storage_bucket TEXT NOT NULL DEFAULT 'bot-media',
    storage_path TEXT NOT NULL,
    public_url TEXT NOT NULL,
    media_type TEXT NOT NULL CHECK (media_type IN ('image', 'video', 'document')),
    mime_type TEXT NOT NULL,
    file_size_bytes BIGINT NOT NULL CHECK (file_size_bytes >= 0),
    telegram_file_id TEXT,
    uploaded_by UUID REFERENCES public.admin_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (storage_bucket, storage_path)
);
CREATE INDEX IF NOT EXISTS idx_media_assets_type ON public.media_assets (media_type, created_at DESC);
CREATE TRIGGER trg_media_assets_updated_at
    BEFORE UPDATE ON public.media_assets
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. telegram_users (consent-based bot users, duplicate-safe on telegram_user_id)
CREATE TABLE IF NOT EXISTS public.telegram_users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    telegram_user_id BIGINT NOT NULL UNIQUE,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    phone_number TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'am')),
    is_subscribed BOOLEAN NOT NULL DEFAULT FALSE,
    consent_status TEXT NOT NULL DEFAULT 'pending' CHECK (consent_status IN ('pending', 'granted', 'revoked')),
    account_status TEXT NOT NULL DEFAULT 'active' CHECK (account_status IN ('active', 'suspended', 'deletion_requested', 'anonymized')),
    registered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_interaction_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_telegram_users_status_sub_lang ON public.telegram_users (account_status, is_subscribed, preferred_language);
CREATE INDEX IF NOT EXISTS idx_telegram_users_last_interaction ON public.telegram_users (last_interaction_at DESC);
CREATE INDEX IF NOT EXISTS idx_telegram_users_registered_at ON public.telegram_users (registered_at DESC);
CREATE TRIGGER trg_telegram_users_updated_at
    BEFORE UPDATE ON public.telegram_users
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 4. user_consents (immutable consent & privacy history)
CREATE TABLE IF NOT EXISTS public.user_consents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.telegram_users(id) ON DELETE CASCADE,
    consent_type TEXT NOT NULL CHECK (consent_type IN ('registration', 'marketing_broadcast', 'phone_collection', 'data_deletion')),
    status TEXT NOT NULL CHECK (status IN ('granted', 'revoked', 'requested', 'completed')),
    source TEXT NOT NULL CHECK (source IN ('bot_command', 'inline_button', 'contact_share', 'admin_action')),
    notes TEXT,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_user_consents_user_type_time ON public.user_consents (user_id, consent_type, recorded_at DESC);

-- 5. bot_settings (dynamic global configuration)
CREATE TABLE IF NOT EXISTS public.bot_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    key TEXT NOT NULL UNIQUE,
    value JSONB NOT NULL DEFAULT '{}'::jsonb,
    description TEXT,
    updated_by UUID REFERENCES public.admin_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TRIGGER trg_bot_settings_updated_at
    BEFORE UPDATE ON public.bot_settings
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 6. bot_messages (configurable command & auto-reply messages in EN/AM)
CREATE TABLE IF NOT EXISTS public.bot_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_key TEXT NOT NULL,
    language TEXT NOT NULL CHECK (language IN ('en', 'am')),
    content_text TEXT NOT NULL,
    parse_mode TEXT NOT NULL DEFAULT 'HTML' CHECK (parse_mode IN ('HTML', 'MarkdownV2', 'PLAIN')),
    media_asset_id UUID REFERENCES public.media_assets(id) ON DELETE SET NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    updated_by UUID REFERENCES public.admin_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (message_key, language)
);
CREATE INDEX IF NOT EXISTS idx_bot_messages_key_active ON public.bot_messages (message_key, is_active);
CREATE TRIGGER trg_bot_messages_updated_at
    BEFORE UPDATE ON public.bot_messages
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 7. menu_items (configurable inline & persistent menu buttons)
CREATE TABLE IF NOT EXISTS public.menu_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    menu_location TEXT NOT NULL CHECK (menu_location IN ('main_reply', 'welcome_inline', 'help_inline')),
    label_en TEXT NOT NULL,
    label_am TEXT NOT NULL,
    action_type TEXT NOT NULL CHECK (action_type IN ('callback', 'url', 'web_app', 'command')),
    action_value TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    requires_consent BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_menu_items_location_order ON public.menu_items (menu_location, is_active, sort_order);
CREATE TRIGGER trg_menu_items_updated_at
    BEFORE UPDATE ON public.menu_items
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 8. translations (bilingual UI/bot string dictionary)
CREATE TABLE IF NOT EXISTS public.translations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    namespace TEXT NOT NULL DEFAULT 'bot',
    key TEXT NOT NULL,
    en_text TEXT NOT NULL,
    am_text TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (namespace, key)
);
CREATE TRIGGER trg_translations_updated_at
    BEFORE UPDATE ON public.translations
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 9. message_templates (reusable broadcast templates)
CREATE TABLE IF NOT EXISTS public.message_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'general',
    title_en TEXT NOT NULL,
    body_en TEXT NOT NULL,
    title_am TEXT NOT NULL,
    body_am TEXT NOT NULL,
    media_asset_id UUID REFERENCES public.media_assets(id) ON DELETE SET NULL,
    buttons JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_by UUID REFERENCES public.admin_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TRIGGER trg_message_templates_updated_at
    BEFORE UPDATE ON public.message_templates
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 10. broadcasts (scheduled and sent broadcast campaigns)
CREATE TABLE IF NOT EXISTS public.broadcasts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    template_id UUID REFERENCES public.message_templates(id) ON DELETE SET NULL,
    content_en TEXT NOT NULL,
    content_am TEXT NOT NULL,
    media_asset_id UUID REFERENCES public.media_assets(id) ON DELETE SET NULL,
    buttons JSONB NOT NULL DEFAULT '[]'::jsonb,
    target_audience JSONB NOT NULL DEFAULT '{"languages":["en","am"],"subscribed_only":true}'::jsonb,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'scheduled', 'processing', 'completed', 'cancelled', 'failed')),
    scheduled_at TIMESTAMPTZ,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    total_targeted INTEGER NOT NULL DEFAULT 0,
    sent_count INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,
    created_by UUID REFERENCES public.admin_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_broadcasts_status_scheduled ON public.broadcasts (status, scheduled_at);
CREATE TRIGGER trg_broadcasts_updated_at
    BEFORE UPDATE ON public.broadcasts
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 11. broadcast_deliveries (per-user ledger preventing duplicate deliveries)
CREATE TABLE IF NOT EXISTS public.broadcast_deliveries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    broadcast_id UUID NOT NULL REFERENCES public.broadcasts(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.telegram_users(id) ON DELETE CASCADE,
    language_used TEXT NOT NULL CHECK (language_used IN ('en', 'am')),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'sent', 'failed', 'skipped_opt_out')),
    telegram_message_id BIGINT,
    error_code TEXT,
    error_message TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    sent_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (broadcast_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_broadcast_deliveries_status ON public.broadcast_deliveries (broadcast_id, status);
CREATE TRIGGER trg_broadcast_deliveries_updated_at
    BEFORE UPDATE ON public.broadcast_deliveries
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 12. integration_settings (external website & compliance-gated tracking)
CREATE TABLE IF NOT EXISTS public.integration_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_key TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    base_url TEXT NOT NULL DEFAULT '',
    is_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    compliance_verified BOOLEAN NOT NULL DEFAULT FALSE,
    config JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_by UUID REFERENCES public.admin_profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TRIGGER trg_integration_settings_updated_at
    BEFORE UPDATE ON public.integration_settings
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 13. audit_logs (immutable security & administrative audit trail)
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_type TEXT NOT NULL CHECK (actor_type IN ('admin', 'system', 'cron', 'bot')),
    actor_id TEXT,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON public.audit_logs (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_resource ON public.audit_logs (resource_type, resource_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor ON public.audit_logs (actor_id);
