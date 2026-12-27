-- 002_rls_policies.sql
-- Enable Row Level Security (RLS) on all tables and define strict policies.
-- The FastAPI backend uses the Supabase service_role key (bypassing RLS after JWT + RBAC verification).
-- Direct client access via anon/authenticated keys is locked down.

ALTER TABLE public.admin_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.media_assets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.telegram_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_consents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.bot_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.bot_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.menu_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.translations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.message_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.broadcasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.broadcast_deliveries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.integration_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Helper function: check if current auth.uid() is an active admin
CREATE OR REPLACE FUNCTION public.is_active_admin()
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1
        FROM public.admin_profiles
        WHERE id = auth.uid() AND is_active = TRUE
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- admin_profiles: authenticated user can read their own profile
CREATE POLICY "admin_profiles_select_own"
    ON public.admin_profiles FOR SELECT
    TO authenticated
    USING (id = auth.uid());

-- Active admins can read operational tables if needed (writes go through FastAPI RBAC)
CREATE POLICY "active_admin_read_bot_settings"
    ON public.bot_settings FOR SELECT
    TO authenticated
    USING (public.is_active_admin());

CREATE POLICY "active_admin_read_bot_messages"
    ON public.bot_messages FOR SELECT
    TO authenticated
    USING (public.is_active_admin());

CREATE POLICY "active_admin_read_menu_items"
    ON public.menu_items FOR SELECT
    TO authenticated
    USING (public.is_active_admin());

CREATE POLICY "active_admin_read_translations"
    ON public.translations FOR SELECT
    TO authenticated
    USING (public.is_active_admin());

CREATE POLICY "active_admin_read_media_assets"
    ON public.media_assets FOR SELECT
    TO authenticated
    USING (public.is_active_admin());

-- Storage bucket setup for bot media
INSERT INTO storage.buckets (id, name, public)
VALUES ('bot-media', 'bot-media', TRUE)
ON CONFLICT (id) DO NOTHING;

CREATE POLICY "Public read access for bot-media"
    ON storage.objects FOR SELECT
    USING (bucket_id = 'bot-media');
