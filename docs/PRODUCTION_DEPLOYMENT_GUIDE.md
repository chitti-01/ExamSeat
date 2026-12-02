# ExamSeat — Production Deployment Guide

## 1. Prerequisites
- Linux or Windows server with **Docker Engine >= 24** and **Docker Compose v2+**
- Minimum **2 vCPU**, **4 GB RAM**, and **20 GB persistent SSD storage** (PostgreSQL + report archives)
- TLS-terminating reverse proxy or university firewall restricting administrative access cleanly

## 2. Environment Configuration
1. Copy the template file at repository root:
   ```bash
   cp .env.production.example .env.production
   ```
2. Populate mandatory secrets in `.env.production` (never commit `.env.production` to Git):
   - `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (24+ character random password)
   - `AUTH_SECRET_KEY` (generate via `python -c "import secrets; print(secrets.token_urlsafe(48))"`)
   - `CORS_ORIGINS` set to exact HTTPS university origin(s), e.g., `https://examseat.university.edu`
   - `INSTITUTION_NAME` set to your university office title stamped on PDFs and Excel exports

## 3. Build & Start Production Stack
Compose configuration lives at [`docker-compose.prod.yml`](file:///e:/ExamSeat/infrastructure/docker-compose.prod.yml), building [`backend/Dockerfile`](file:///e:/ExamSeat/backend/Dockerfile) and [`frontend/Dockerfile`](file:///e:/ExamSeat/frontend/Dockerfile):

```bash
docker compose -f infrastructure/docker-compose.prod.yml --env-file .env.production up -d --build
```

Startup flow:
1. `examseat-postgres-prod` starts PostgreSQL 16 with persistent volume `examseat_pgdata` and passes `pg_isready` health check.
2. `examseat-backend-prod` automatically executes `alembic upgrade head` against PostgreSQL before launching `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2` as non-root user `examseat`.
3. `examseat-frontend-prod` serves the production Vite build over Nginx and proxies `/api/` and `/health` internally to `backend:8000`.

## 4. Verification Checklist After Startup
```bash
# Container health & status
docker compose -f infrastructure/docker-compose.prod.yml --env-file .env.production ps

# Backend & Database health checks
curl -fsS http://127.0.0.1/health
curl -fsS http://127.0.0.1/api/v1/health/db
```

## 5. Initial Administrator Onboarding
1. Navigate to `https://<your-domain>/login`.
2. ExamSeat automatically detects zero users (`/api/v1/auth/bootstrap-status`) and presents **Initial Super Admin Setup**.
3. Create the initial `SUPER_ADMIN` account, then open **Users & Audit** (`/users`) to provision `EXAM_CONTROLLER`, `ADMIN`, `INVIGILATOR` (with assigned room scope), and `VIEWER` accounts.
4. Open **Settings** (`/settings`) and record university rule confirmations (`V-01`–`V-10`) once formally signed off by the Controller of Examinations.
