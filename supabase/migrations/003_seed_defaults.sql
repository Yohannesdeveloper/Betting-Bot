-- 003_seed_defaults.sql
-- Default bilingual (English & Amharic) bot content, settings, menus, and compliance-gated integration placeholders.

INSERT INTO public.bot_settings (key, value, description) VALUES
    ('bot_name', '{"en": "PixelHarbor Guide", "am": "PixelHarbor መመሪያ"}'::jsonb, 'Display name for the bot'),
    ('default_language', '"en"'::jsonb, 'Fallback language for new users'),
    ('phone_collection_enabled', 'false'::jsonb, 'Whether optional phone number sharing is prompted'),
    ('age_gate_enabled', 'true'::jsonb, 'Require 18+ / 21+ eligibility acknowledgement in consent'),
    ('welcome_media_asset_id', 'null'::jsonb, 'Optional media_assets UUID for /start banner')
ON CONFLICT (key) DO NOTHING;

INSERT INTO public.bot_messages (message_key, language, content_text, parse_mode) VALUES
    (
        'welcome',
        'en',
        E'<b>Welcome to PixelHarbor Guide.</b>\n\nPlease use the menu below to browse our official guides, update your announcement preferences, or reach our support team.\n\n<i>By continuing, you confirm that you meet the legal age requirement in your jurisdiction.</i>',
        'HTML'
    ),
    (
        'welcome',
        'am',
        E'<b>ወደ PixelHarbor መመሪያ እንኳን በደህና መጡ።</b>\n\nኦፊሴላዊ መመሪያዎቻችንን ለማየት፣ የማስታወቂያ ምርጫዎን ለማስተካከል ወይም የድጋፍ ቡድናችንን ለማግኘት ከታች ያለውን ምናሌ ይጠቀሙ።\n\n<i>በመቀጠልዎ በሚኖሩበት አካባቢ ህግ መሰረት ህጋዊ እድሜ ላይ መሆንዎን ያረጋግጣሉ።</i>',
        'HTML'
    ),
    (
        'help',
        'en',
        E'<b>Help &amp; Quick Guide</b>\n\nUse any of the commands below to manage your experience:\n\n• /start — Open the welcome banner and main menu\n• /language — Switch between English and Amharic\n• /subscribe — Turn on official announcements\n• /unsubscribe — Stop receiving announcements immediately\n• /privacy — Read our privacy policy or request data removal\n• /support — Contact our support team\n\n<i>All messages are sent only with your permission.</i>',
        'HTML'
    ),
    (
        'help',
        'am',
        E'<b>እገዛ እና ፈጣን መመሪያ</b>\n\nአገልግሎቱን ለማስተዳደር ከታች ያሉትን ትዕዛዞች መጠቀም ይችላሉ፦\n\n• /start — የመግቢያ መልዕክቱን እና ዋናውን ምናሌ ይክፈቱ\n• /language — ቋንቋውን ወደ እንግሊዝኛ ወይም አማርኛ ይቀይሩ\n• /subscribe — ኦፊሴላዊ ማስታወቂያዎችን ያብሩ\n• /unsubscribe — ከማስታወቂያዎች ወዲያውኑ ይውጡ\n• /privacy — የግላዊነት ፖሊሲውን ያንብቡ ወይም የውሂብ ስረዛ ይጠይቁ\n• /support — የድጋፍ ቡድናችንን ያግኙ\n\n<i>ሁሉም መልዕክቶች የሚላኩት በእርስዎ ፈቃድ ብቻ ነው።</i>',
        'HTML'
    ),
    (
        'privacy',
        'en',
        E'<b>Privacy &amp; Your Data</b>\n\n<b>What we keep</b>\nOnly your Telegram user ID, display name, language choice, and subscription consent.\n\n<b>Why we keep it</b>\nTo remember your language and send updates only if you have opted in.\n\n<b>Your rights</b>\nSend /unsubscribe at any time to stop announcements, or tap the button below to request full removal of your personal data.',
        'HTML'
    ),
    (
        'privacy',
        'am',
        E'<b>ግላዊነት እና የእርስዎ ውሂብ</b>\n\n<b>የምናስቀምጠው መረጃ</b>\nየቴሌግራም መለያ ቁጥርዎን፣ ስምዎን፣ የቋንቋ ምርጫዎን እና የስምምነት ሁኔታዎን ብቻ።\n\n<b>ለምን እንጠቀምበታለን</b>\nቋንቋዎን ለማስታወስ እና በፈቃድዎ ብቻ መረጃዎችን ለመላክ።\n\n<b>የእርስዎ መብቶች</b>\nማስታወቂያዎችን ለማቆም በማንኛውም ጊዜ /unsubscribe ይላኩ፣ ወይም የግል ውሂብዎ ሙሉ በሙሉ እንዲሰረዝ ከታች ያለውን ቁልፍ ይጫኑ።',
        'HTML'
    ),
    (
        'support',
        'en',
        E'<b>Customer Support</b>\n\nNeed help with your account, language settings, or announcements?\n\n• <b>Website Support:</b> Use the official links in the /start menu\n• <b>Privacy Requests:</b> Send /privacy to request data removal\n• <b>Eligibility:</b> Services are available strictly to users of legal age in their jurisdiction\n\nOur team responds during standard operating hours.',
        'HTML'
    ),
    (
        'support',
        'am',
        E'<b>የደንበኞች ድጋፍ</b>\n\nበመለያዎ፣ በቋንቋ ቅንብርዎ ወይም በማስታወቂያዎች ላይ እገዛ ይፈልጋሉ?\n\n• <b>የድረ-ገጽ ድጋፍ፦</b> በ /start ምናሌ ውስጥ ያሉትን ኦፊሴላዊ አገናኞች ይጠቀሙ\n• <b>የግላዊነት ጥያቄዎች፦</b> ውሂብዎ እንዲሰረዝ ለመጠየቅ /privacy ይላኩ\n• <b>ብቁነት፦</b> አገልግሎቱ የሚሰጠው በአካባቢያቸው ህግ መሰረት ህጋዊ እድሜ ላይ ለደረሱ ተጠቃሚዎች ብቻ ነው\n\nቡድናችን በመደበኛ የስራ ሰዓታት ውስጥ ምላሽ ይሰጣል።',
        'HTML'
    ),
    (
        'subscribe_confirm',
        'en',
        'You are now subscribed to official announcements. If you ever wish to stop receiving them, send /unsubscribe.',
        'HTML'
    ),
    (
        'subscribe_confirm',
        'am',
        'ለኦፊሴላዊ ማስታወቂያዎች በተሳካ ሁኔታ ተመዝግበዋል። መልዕክቶችን ማቆም ከፈለጉ በማንኛውም ጊዜ /unsubscribe ይላኩ።',
        'HTML'
    ),
    (
        'unsubscribe_confirm',
        'en',
        'You have been unsubscribed. You will no longer receive broadcast announcements from us.',
        'HTML'
    ),
    (
        'unsubscribe_confirm',
        'am',
        'ከማስታወቂያዎች ወጥተዋል። ከአሁን በኋላ የብሮድካስት መልዕክቶች አይደርሱዎትም።',
        'HTML'
    )
ON CONFLICT (message_key, language) DO UPDATE
SET content_text = EXCLUDED.content_text,
    parse_mode = EXCLUDED.parse_mode,
    is_active = TRUE;

INSERT INTO public.translations (namespace, key, en_text, am_text, description) VALUES
    ('bot', 'choose_language', 'Please select your preferred language:', 'እባክዎ የሚመርጡትን ቋንቋ ይምረጡ፦', 'Language selection prompt'),
    ('bot', 'language_updated', 'Your language has been set to English.', 'ቋንቋዎ ወደ አማርኛ ተቀይሯል።', 'Confirmation after switching language'),
    ('bot', 'consent_prompt', 'To proceed, please confirm that you are of legal age in your jurisdiction and accept our Privacy Notice so we may send you updates here.', 'ለመቀጠል እባክዎ በሚኖሩበት አካባቢ ህጋዊ እድሜ ላይ መሆንዎን ያረጋግጡ እና መረጃዎችን ልንልክልዎ እንድንችል የግላዊነት ማስታወቂያችንን ይቀበሉ።', 'Consent gate message'),
    ('bot', 'consent_declined', 'Understood. We have not registered you for broadcasts. You may send /start at any time if you decide to continue.', 'ተረድተናል። ለማስታወቂያዎች አልመዘገብንዎትም። ለመቀጠል ከወሰኑ በማንኛውም ጊዜ /start መላክ ይችላሉ።', 'Declined consent response'),
    ('bot', 'deletion_requested', 'Your request has been logged. An administrator will review and remove your personal data shortly.', 'ጥያቄዎ ተመዝግቧል። አስተዳዳሪ የግል ውሂብዎን በቅርቡ ገምግሞ ያስወግዳል።', 'Deletion request confirmation'),
    ('button', 'agree_consent', 'I Agree & Continue', 'እስማማለሁ እና እቀጥላለሁ', 'Consent accept button'),
    ('button', 'decline_consent', 'Decline', 'አልቀበልም', 'Consent decline button'),
    ('button', 'request_deletion', 'Request Data Deletion', 'የውሂብ ስረዛ ጠይቅ', 'Privacy deletion button'),
    ('button', 'share_phone', 'Share Phone (Optional)', 'ስልክ ቁጥር ያጋሩ (አማራጭ)', 'Optional phone share button'),
    ('button', 'skip_phone', 'Skip', 'ዝለል', 'Skip phone button')
ON CONFLICT (namespace, key) DO UPDATE
SET en_text = EXCLUDED.en_text,
    am_text = EXCLUDED.am_text;

INSERT INTO public.menu_items (menu_location, label_en, label_am, action_type, action_value, sort_order, is_active, requires_consent) VALUES
    ('welcome_inline', '🎰 Play Now!', '🎰 አሁኑን ይጫወቱ!', 'url', 'https://example.com', 1, TRUE, TRUE),
    ('welcome_inline', '📲 Open in App', '📲 በመተግበሪያው ውስጥ', 'web_app', 'https://example.com', 2, TRUE, TRUE),
    ('main_reply', 'Help', 'እገዛ', 'command', '/help', 1, TRUE, FALSE),
    ('main_reply', 'Language', 'ቋንቋ', 'command', '/language', 2, TRUE, FALSE),
    ('main_reply', 'Support', 'ድጋፍ', 'command', '/support', 3, TRUE, FALSE),
    ('main_reply', 'Privacy', 'ግላዊነት', 'command', '/privacy', 4, TRUE, FALSE)
ON CONFLICT DO NOTHING;

INSERT INTO public.integration_settings (provider_key, display_name, base_url, is_enabled, compliance_verified, config) VALUES
    ('external_affiliate_platform', 'External Affiliate Platform', '', FALSE, FALSE, '{"status":"pending_official_api_docs","note":"Regulated marketing and conversion tracking remain disabled until official API documentation, legal authorization, privacy requirements, and age/jurisdiction safeguards are verified."}'::jsonb)
ON CONFLICT (provider_key) DO NOTHING;
