# ExamSeat — Development Roadmap

## Phase 1: Project Initialization & Foundation *(Completed)*
- Monorepo scaffolding (`frontend/`, `backend/`, `infrastructure/`, `docs/`).
- PostgreSQL 16 Docker Compose setup with persistent volume `examseat_pgdata` and health check.
- FastAPI core, SQLAlchemy 2.0 + Alembic baseline, structured JSON logging, centralized error handling, and health endpoints.
- React + TypeScript + Vite + Tailwind CSS v4 + shadcn/ui administration shell.

---

## Phase 2: Student Management & Guided Excel Import *(Completed on `feature/student-management`)*
- Configurable `Branch` master (`branches` table + `/api/v1/branches` APIs + Branch Manager UI).
- Reusable `Student` master (`students` table + `/api/v1/students` CRUD, search, filters, sorting, pagination, soft deactivation).
- Configurable `UsnParserService` (`2082408047` hypothesis pattern, ambiguity & unknown-branch warnings).
- Guided 7-step Excel import workflow (`.xlsx`/`.xls`), conflict policies (`insert_only`, `update_existing`, `skip_existing`), transaction rollback protection, and `.xlsx` failed-row downloads.

---

## Phase 3A: Block, Room & Physical Seating Configuration *(Completed on `feature/room-management`)*
- `Block`, `Room`, `Bench`, and `SeatPosition` relational schema (`6f988bf2b9cb` Alembic migration).
- Block CRUD + safe deletion (blocks deletion if rooms are associated).
- Room CRUD + search, block/floor/status filters, soft deactivation.
- Visual desktop Room Layout Editor supporting mixed **Three-Seater** and **Two-Seater** benches, custom row/column grid placement, bench type switching, and individual seat activation/deactivation.
- Authoritative backend capacity calculator (`calculated_capacity = total active seats on active benches`).

---

## Phase 3B: Examinations & Regular Seating Allocation Engine *(Next)*
**Prerequisites:** Confirmation of university rules `V-02`, `V-03`, `V-04`, `V-07`, `V-08`, and `V-09` in `docs/ALLOCATION_RULES.md`.
- `examinations`, `exam_sessions`, `subjects`, and `exam_registrations` management.
- Regular seating allocation engine (`app/services/allocation/`) applying Senior/Junior bench policies onto physical `SeatPosition` entities.

---

## Phase 4: Elective Examination Seating Engine
**Prerequisites:** Confirmation of elective overflow and room-sharing rules (`V-05`, `V-06`).
- Dedicated elective allocation workflow (`app/services/elective/`) isolated from regular seating.

---

## Phase 5: Official Reports & Exports (Excel & PDF)
**Prerequisites:** Confirmation of official university templates (`V-10`).
- OpenPyXL Excel room-wise seating exports (`app/services/excel/`).
- ReportLab official examination notice PDFs and invigilator seating charts (`app/services/pdf/`).

---

## Phase 6: Authentication, Audit & Production Hardening
- Role-based access control, audit trails, CI/CD, and production deployment hardening.
