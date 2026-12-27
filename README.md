# PixelHarbor Guide Bot & Administration Dashboard

Production-ready bilingual (English / Amharic) Telegram bot (`aiogram 3.x` + `FastAPI`), Supabase PostgreSQL backend, and Next.js App Router administration dashboard.

## Structure
- `backend/` — FastAPI REST API, aiogram 3.x bot handlers, broadcast engine, analytics, OpenPyXL Excel/CSV reports, and Pytest suite.
- `frontend/` — Next.js App Router + TypeScript + Tailwind CSS + shadcn/ui-style components + Recharts + TanStack Query.
- `supabase/migrations/` — Normalized PostgreSQL schema, RLS policies, default bilingual seed data, and `pg_cron` broadcast trigger template.
- `docs/` — Deployment, security, and backup procedures.

## Quick Start (Local Development)

### 1. Supabase
Apply `supabase/migrations/001_init_schema.sql`, `002_rls_policies.sql`, and `003_seed_defaults.sql` to your Supabase project.

### 2. Backend
```bash
cd backend
cp .env.example .env
python -m venv .venv
.venv\Scripts\activate  # or source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

### 4. Tests
```bash
cd backend
pytest -v
```
