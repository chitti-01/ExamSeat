# ExamSeat — Development Roadmap

## Phase 1: Project Initialization & Foundation *(Current)*
**Status:** Complete (Foundation)
- Monorepo scaffolding (`frontend/`, `backend/`, `infrastructure/`, `docs/`).
- PostgreSQL 16 Docker Compose setup with persistent volume, health check, and separate dev overlay.
- FastAPI application core: environment config, SQLAlchemy 2.0 + Alembic baseline, structured JSON logging, centralized exception handling, CORS, and health endpoints (`/health`, `/api/v1/health`, `/api/v1/health/database`).
- React + TypeScript + Vite + Tailwind CSS + shadcn/ui administration shell with 9 sidebar modules and placeholder dashboard cards.
- Core architecture, database design, allocation rules, and roadmap documentation.

---

## Phase 2: Master Data & Examination Setup
**Prerequisites:** University verification of USN format (`V-01`) and Excel input column formats (`V-10`).
- Initial Alembic migrations for `usn_branch_mappings`, `students`, `blocks`, `rooms`, `room_bench_configurations`, `examinations`, `exam_sessions`, and `subjects`.
- CRUD APIs and UI screens for **Students**, **Blocks & Rooms** (with automatic bench-derived capacity calculation), and **Examinations**.
- Excel student & registration ingestion pipeline using Pandas and OpenPyXL with validation reports.

---

## Phase 3: Regular Examination Seating Engine
**Prerequisites:** Verification of Senior/Junior definitions (`V-02`), adjacency constraints (`V-03`, `V-04`), traversal order (`V-07`), and partial-bench policies (`V-08`).
- Deterministic regular seating allocation service under `app/services/allocation/`.
- Support for 3-seater (`Senior – Junior – Senior`) and 2-seater (`Junior – Senior`) bench patterns.
- Dry-run feasibility check (capacity vs. registered headcount) before persisting plans.
- Interactive room-matrix preview in **Regular Seating** and **Generated Arrangements**.

---

## Phase 4: Elective Examination Seating Engine
**Prerequisites:** Verification of elective overflow and room-sharing rules (`V-05`, `V-06`).
- Dedicated elective allocation workflow under `app/services/elective/`.
- Single-room grouping for cohorts fitting within a single room's capacity, plus deterministic overflow handling.
- Conflict validation ensuring regular and elective plans remain cleanly isolated.

---

## Phase 5: Official Reports & Exports (Excel & PDF)
**Prerequisites:** Verification of official university templates (`V-10`).
- Excel workbook generator (`app/services/excel/`) via OpenPyXL for room-wise lists and summary sheets.
- Printable PDF generator (`app/services/pdf/`) via ReportLab for door notices, invigilator attendance charts, and master seating boards.
- Download and audit history in **Reports**.

---

## Phase 6: Authentication, Audit & Production Hardening
- Role-based access control (Exam Controller, Coordinators, Read-Only Viewers).
- Immutable audit logs for plan generation, overrides, and exports.
- Production containerization, CI/CD checks, automated backup procedures, and load testing.
