# ExamSeat

**Automated Examination Seating Management System** for university examination administration.

ExamSeat replaces manual Excel and PDF seating chart preparation with a structured, auditable, full-stack web platform built with React, TypeScript, FastAPI, SQLAlchemy 2.0, PostgreSQL, and Docker Compose.

> **Current Stage:** Phase 1 — Project Initialization & Foundation.  
> Seating allocation algorithms, elective grouping logic, and final examination PDF exports are intentionally deferred to Phases 3–5.

---

## Project Structure

```text
ExamSeat/
├── backend/                  # FastAPI + SQLAlchemy 2.0 + Alembic API
│   ├── alembic/              # Database migration environment
│   ├── app/
│   │   ├── api/              # Versioned REST routes (/api/v1)
│   │   ├── core/             # Config, DB engine/Base, logging, exceptions
│   │   ├── models/           # SQLAlchemy 2.0 ORM base & mixins
│   │   ├── repositories/     # Database access layer
│   │   ├── schemas/          # Pydantic v2 schemas
│   │   ├── services/         # Business logic + allocation/elective/excel/pdf placeholders
│   │   └── main.py           # FastAPI app factory & root /health endpoint
│   ├── tests/                # Pytest suite
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 # React + TypeScript + Vite + Tailwind + shadcn/ui
│   ├── src/
│   │   ├── components/       # UI primitives & layout components
│   │   ├── hooks/            # TanStack Query hooks
│   │   ├── layouts/          # Dashboard shell layout
│   │   ├── lib/              # Utilities & QueryClient
│   │   ├── pages/            # Dashboard & 8 module placeholder pages
│   │   ├── services/         # Typed API client & health service
│   │   └── types/            # Strict TypeScript definitions
│   ├── package.json
│   └── .env.example
├── infrastructure/           # PostgreSQL Docker Compose configuration
│   ├── docker-compose.yml
│   └── docker-compose.dev.yml
├── docs/                     # Architecture, DB design, rules, roadmap
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── DATABASE_DESIGN.md
│   ├── ALLOCATION_RULES.md
│   └── DEVELOPMENT_ROADMAP.md
├── .env.example
├── .gitignore
└── README.md
```

---

## Prerequisites

- **Node.js** 20+ (verified on v24.4.1) & **npm**
- **Python** 3.11+ (verified on 3.13.6)
- **Docker** & **Docker Compose** (for containerized PostgreSQL)

---

## 1. Environment Configuration

Copy the root template to `.env` (gitignored) and set local development credentials:

```bash
cp .env.example .env
```

> Never commit `.env` or use production credentials in local development templates.

---

## 2. Database Setup (PostgreSQL via Docker Compose)

Validate the merged Compose configuration:

```bash
docker compose --env-file .env -f infrastructure/docker-compose.yml -f infrastructure/docker-compose.dev.yml config
```

Start PostgreSQL in development mode:

```bash
docker compose --env-file .env -f infrastructure/docker-compose.yml -f infrastructure/docker-compose.dev.yml up -d
```

Check container health:

```bash
docker compose --env-file .env -f infrastructure/docker-compose.yml -f infrastructure/docker-compose.dev.yml ps
```

---

## 3. Running the Backend Independently

Create a Python virtual environment and install dependencies:

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Verify Alembic connectivity (requires PostgreSQL running and `.env` configured):

```bash
alembic current
```

Start the FastAPI development server:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Available Phase 1 health endpoints:
- `GET http://127.0.0.1:8000/health`
- `GET http://127.0.0.1:8000/api/v1/health`
- `GET http://127.0.0.1:8000/api/v1/health/database`

Run backend tests:

```bash
pytest -v
```

---

## 4. Running the Frontend Independently

Install dependencies and run the Vite development server:

```bash
cd frontend
npm install
npm run dev
```

The UI runs at `http://localhost:5173`. If the backend API is offline, the dashboard continues running in standalone mode and clearly indicates API connectivity status.

Run TypeScript type-checking and production build:

```bash
npm run typecheck
npm run build
```

---

## Documentation

- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [Allocation Rules](docs/ALLOCATION_RULES.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
