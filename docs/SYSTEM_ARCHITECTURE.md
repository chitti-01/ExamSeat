# ExamSeat — System Architecture

## 1. Overview

ExamSeat is a production-oriented Automated Examination Seating Management System designed to replace manual Excel- and PDF-based examination seating preparation at a university.

The platform is organized as a modular monorepo with independently runnable frontend, backend, and database infrastructure tiers:

```text
ExamSeat/
├── frontend/          # React + TypeScript + Vite administration dashboard
├── backend/           # FastAPI + SQLAlchemy 2.0 + Alembic REST API
├── infrastructure/    # Docker Compose definitions for PostgreSQL
├── docs/              # Architecture, database design, allocation rules, roadmap
├── .env.example       # Environment variable template (no production secrets)
└── README.md          # Developer setup and operations guide
```

---

## 2. High-Level Component Architecture

```mermaid
flowchart LR
    Admin["University Exam Office"] --> FE["Frontend (React + TypeScript + Vite)"]
    FE -->|"REST JSON (/api/v1/*)"| API["Backend API (FastAPI)"]
    API --> SVC["Service Layer\n(allocation, elective, excel, pdf, health)"]
    SVC --> REPO["Repository Layer\n(SQLAlchemy 2.0 Sessions)"]
    REPO --> DB[("PostgreSQL 16\n(Docker Volume)")]
```

---

## 3. Technology Stack

| Layer | Technologies | Responsibility |
| --- | --- | --- |
| Frontend | React 19, TypeScript (strict), Vite, Tailwind CSS, shadcn/ui, Lucide React, React Router, TanStack Query | Administration dashboard, master data UI, seating inspection, and health visibility |
| Backend API | Python 3.13, FastAPI, Pydantic v2, pydantic-settings, Uvicorn | Typed REST endpoints under `/api/v1`, validation, CORS, request correlation |
| Data & Migrations | SQLAlchemy 2.0, `psycopg` v3, Alembic, PostgreSQL 16 | Relational persistence, naming conventions, schema migrations |
| Document Processing | Pandas, OpenPyXL, ReportLab | Excel ingestion/export and printable PDF examination seating charts (Phases 2–5) |

---

## 4. Backend Layered Design

The backend enforces strict separation of concerns under `backend/app/`:

1. **API Layer (`app/api/`)**: Versioned FastAPI routers (`/api/v1/*`) handling HTTP request parsing, dependency injection, and response serialization.
2. **Core Layer (`app/core/`)**:
   - `config.py`: `BaseSettings` reading `.env` and environment variables (`DATABASE_URL` or `POSTGRES_*`).
   - `database.py`: SQLAlchemy 2.0 `DeclarativeBase` with standardized constraint naming conventions, lazy engine initialization, `pool_pre_ping=True`, and scoped session dependency `get_db`.
   - `exceptions.py`: `AppException` hierarchy and centralized handlers returning consistent JSON error envelopes with `request_id`.
   - `logging.py`: Single-line JSON structured logging to stdout with `X-Request-ID` propagation via `ContextVar` and `RequestLoggingMiddleware`.
3. **Schemas (`app/schemas/`)**: Pydantic v2 request/response contracts decoupled from ORM models.
4. **Services (`app/services/`)**: Business workflows isolated from HTTP transport:
   - `health_service.py` (Phase 1)
   - `allocation/` — Regular seating allocation engine (Phase 3 placeholder)
   - `elective/` — Elective seating room-grouping engine (Phase 4 placeholder)
   - `excel/` — Pandas/OpenPyXL spreadsheet ingestion & export (Phase 2/5 placeholder)
   - `pdf/` — ReportLab official notice & chart generation (Phase 5 placeholder)
5. **Repositories (`app/repositories/`)**: Encapsulated SQLAlchemy queries and database diagnostics (`health_repository.py` in Phase 1).
6. **Models (`app/models/`)**: SQLAlchemy 2.0 ORM definitions (`Base` and `TimestampMixin` in Phase 1; domain entities deferred to Phase 2).

---

## 5. Frontend Architecture

The frontend (`frontend/src/`) runs independently from the backend and degrades gracefully when the API is offline:

- `layouts/DashboardLayout.tsx`: Responsive shell with persistent desktop sidebar, mobile slide-over drawer, and sticky top navigation bar.
- `components/ui/`: Reusable shadcn/ui-styled primitives (`Button`, `Card`, `Badge`, `Separator`).
- `components/layout/`: Domain shell widgets (`Sidebar`, `Topbar`, `StatCard`, `ModulePlaceholderPage`).
- `services/` & `hooks/`: Typed `fetch` client (`apiClient.ts`) and TanStack Query hooks (`useHealth.ts`) consuming `VITE_API_BASE_URL`.
- `pages/`: Dashboard overview plus routes for all 9 administration modules.

---

## 6. Security & Configuration Principles

- **No hardcoded credentials**: All database credentials and environment-specific settings are loaded from `.env` or container environment variables.
- **CORS restriction**: Origins are explicitly configured via `CORS_ORIGINS`.
- **Safe error responses**: Unhandled exceptions log full stack traces internally while returning sanitized JSON errors (`INTERNAL_SERVER_ERROR`) with a `request_id` to clients.
- **Independent runtime**: Frontend builds and serves without requiring a live backend; backend `/health` and `/api/v1/health` remain responsive even when PostgreSQL is offline, while `/api/v1/health/database` reports HTTP `503` cleanly.
