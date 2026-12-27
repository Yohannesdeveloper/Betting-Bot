-- 004_cron_jobs.sql
-- Supabase Cron configuration using pg_cron and pg_net to trigger the FastAPI broadcast runner.
-- Replace <BACKEND_URL> and <CRON_JOB_SECRET> with your deployed backend URL and secret before enabling in production.

CREATE EXTENSION IF NOT EXISTS pg_cron;
CREATE EXTENSION IF NOT EXISTS pg_net;

-- Example scheduled job (runs every minute to process due scheduled broadcasts):
-- SELECT cron.schedule(
--     'process-scheduled-broadcasts',
--     '* * * * *',
--     $$
--     SELECT net.http_post(
--         url := 'https://<BACKEND_URL>/api/v1/jobs/run-broadcasts',
--         headers := jsonb_build_object(
--             'Content-Type', 'application/json',
--             'X-Cron-Secret', '<CRON_JOB_SECRET>'
--         ),
--         body := '{}'::jsonb
--     );
--     $$
-- );
