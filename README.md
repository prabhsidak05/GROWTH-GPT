# GrowthGPT — AI-Powered Business Growth SaaS Platform

GrowthGPT is a full-stack multi-tenant SaaS analytics and AI growth copilot platform built with **Next.js**, **FastAPI**, **SQLAlchemy 2.0** (PostgreSQL / MySQL / Supabase), **OpenAI API**, and **Docker Compose**.

## Key Capabilities

- **Multi-Tenant Authentication & RBAC**: JWT access/refresh tokens + Google OAuth 2.0 with workspace-scoped teams (`owner`, `admin`, `analyst`, `viewer`), member invitations, role management, and audit trails.
- **Database-Agnostic SQLAlchemy Repository Layer**: Standard SQLAlchemy 2.0 repositories (`backend/app/repositories/`) + dialect-aware engine factory (`backend/app/db/engine.py`) supporting **PostgreSQL**, **MySQL**, **Supabase**, and **SQLite** interchangeably via `DB_BACKEND` & `DATABASE_URL`.
- **35 REST API Endpoints**: Interactive OpenAPI docs (`/docs`) powering real-time SaaS KPIs (MRR, ARR, NRR, LTV:CAC, CAC Payback), revenue waterfalls, channel attribution ROI, lifecycle funnels, cohort retention matrices, and JSON/CSV metric ingestion.
- **Extensible CRM OAuth Framework**: Pluggable `BaseCRMConnector` + `CRMRegistry` (`backend/app/integrations/`) with **Salesforce** and **HubSpot** OAuth 2.0 flows (live or sandbox mode) and live deal/revenue sync.
- **OpenAI Growth Copilot**: Generates executive business briefs, runs an ICE-scored growth recommendation engine, and powers a multi-turn conversational growth-analyst grounded in live workspace telemetry (with a deterministic analytical fallback when `OPENAI_API_KEY` is omitted).

## Quickstart with Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

- **Frontend (Next.js)**: `http://localhost:3000`
- **Backend API & Swagger Docs**: `http://localhost:8000/docs`

Click **"One-Click Demo Workspace (Acme Cloud AI)"** on the login screen to explore immediately, or sign in with:
- Owner: `alex@growthgpt.io` / `GrowthGPT2026!`
- Viewer (RBAC demo): `jordan@growthgpt.io` / `GrowthGPT2026!`

## Local Development (Without Docker)

### Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend test suite:
```bash
cd backend
pytest -v
```

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

## Switching Databases (PostgreSQL / MySQL / Supabase)

Set `DB_BACKEND` and `DATABASE_URL` in `.env`:
- **PostgreSQL**: `DB_BACKEND=postgresql`, `DATABASE_URL=postgresql://user:pass@host:5432/growthgpt`
- **MySQL**: `DB_BACKEND=mysql`, `DATABASE_URL=mysql://user:pass@host:3306/growthgpt`
- **Supabase**: `DB_BACKEND=supabase`, `DATABASE_URL=supabase://postgres:pass@db.<ref>.supabase.co:5432/postgres` (+ `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`)
