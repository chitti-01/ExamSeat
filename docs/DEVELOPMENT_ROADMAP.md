# ExamSeat — Development Roadmap

## Phase 1: Project Initialization & Foundation *(Completed)*
- Monorepo scaffolding (`frontend/`, `backend/`, `infrastructure/`, `docs/`).
- PostgreSQL 16 Docker Compose setup with persistent volume `examseat_pgdata` and health check.
- FastAPI application core: environment config, SQLAlchemy 2.0 + Alembic baseline, structured JSON logging, centralized exception handling, CORS, and health endpoints (`/health`, `/api/v1/health`, `/api/v1/health/database`).
- React + TypeScript + Vite + Tailwind CSS v4 + shadcn/ui administration shell with 9 sidebar modules.
- Phase 1 baseline published to GitHub `main`.

---

## Phase 2: Student Management & Guided Excel Import *(Completed on `feature/student-management`)*
- Configurable `Branch` master (`branches` table + `/api/v1/branches` APIs + Branch Manager UI) with zero hardcoded branch codes.
- Reusable `Student` master (`students` table + `/api/v1/students` CRUD, search, branch/year/status filtering, sorting, pagination, stats, and soft deactivation).
- Configurable `UsnParserService` supporting the unverified `2082408047` hypothesis pattern with ambiguity detection, unknown-branch warnings, and JSON pattern overrides (`USN_PATTERNS_JSON`).
- Guided 7-step Excel import workflow (`.xlsx` and `.xls`) with `StudentImport` / `StudentImportRow` persistence, column mapping, row-level preview, manual correction overrides, explicit conflict policies (`insert_only`, `update_existing`, `skip_existing`), transaction rollback protection, and downloadable `.xlsx` error reports.
- Full unit/integration test suites for backend (`pytest`) and frontend (`vitest`, `tsc`, `vite build`).

---

## Phase 3: Blocks, Rooms & Regular Examination Seating Engine *(Next)*
**Prerequisites:** Confirmation of university rules `V-02`, `V-03`, `V-04`, `V-07`, `V-08`, and `V-09` in `docs/ALLOCATION_RULES.md`.
- `blocks`, `rooms`, and `room_bench_configurations` models and APIs with capacity automatically derived from physical 2-seater and 3-seater bench counts.
- `examinations`, `exam_sessions`, `subjects`, and `exam_registrations` management.
- Deterministic regular seating allocation service (`app/services/allocation/`) supporting 3-seater (`Senior – Junior – Senior`) and 2-seater (`Junior – Senior`) bench patterns.

---

## Phase 4: Elective Examination Seating Engine
**Prerequisites:** Confirmation of elective overflow and room-sharing rules (`V-05`, `V-06`).
- Dedicated elective allocation workflow (`app/services/elective/`) isolated from regular seating.
- Single-room grouping for students taking the same elective when capacity permits, plus verified overflow handling.

---

## Phase 5: Official Reports & Exports (Excel & PDF)
**Prerequisites:** Confirmation of official university templates (`V-10`).
- OpenPyXL Excel room-wise seating exports (`app/services/excel/`).
- ReportLab official examination notice PDFs and invigilator seating charts (`app/services/pdf/`).

---

## Phase 6: Authentication, Audit & Production Hardening
- Role-based access control, audit trails, CI/CD, and production deployment hardening.
