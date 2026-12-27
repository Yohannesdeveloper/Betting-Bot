# Deployment, Security & Backup Runbook

## 1. Environment Variables
- Never expose `TELEGRAM_BOT_TOKEN`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, or `CRON_JOB_SECRET` to the frontend.
- Configure `BACKEND_URL` with HTTPS so FastAPI can register the Telegram webhook at `/webhook/telegram` with `X-Telegram-Bot-Api-Secret-Token`.

## 2. Scheduled Broadcasts (Supabase Cron)
Update `supabase/migrations/004_cron_jobs.sql` with your production `BACKEND_URL` and `CRON_JOB_SECRET` and run it in the Supabase SQL Editor to trigger `/api/v1/jobs/run-broadcasts` every minute.

## 3. External Website Integrations
- Regulated affiliate, campaign, lead, and conversion tracking must remain disabled (`compliance_verified = false`) until official API documentation, legal authorization, privacy disclosures, and age/jurisdiction safeguards are verified.

## 4. Database Backup & Recovery
- Enable Supabase Point-in-Time Recovery (PITR) or daily automated backups.
- Schedule `pg_dump` exports to encrypted object storage prior to schema migrations.
