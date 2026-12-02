# ExamSeat — Database Design

## 1. Current Schema Status (Phase 2 Implemented)

- **Database Engine**: PostgreSQL 16 (`postgres:16-alpine` via Docker Compose) with persistent named volume `examseat_pgdata`.
- **ORM Base**: `app.core.database.Base` (SQLAlchemy 2.0 `DeclarativeBase`) configured with deterministic Alembic constraint naming conventions (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`).
- **Alembic Baseline Migration**: `5ca54df2a55f_create_student_management_tables.py` creates the four Phase 2 Student Management tables:
  1. `branches`
  2. `students`
  3. `student_imports`
  4. `student_import_rows`

Tables for blocks/rooms, examinations, seating plans, and seat assignments remain planned for Phases 3–5.

---

## 2. Implemented Phase 2 Tables

### 2.1 `branches` (Configurable Branch Master)
Stores university academic branches without hardcoding branch codes in application logic.
- `id` (`UUID`, PK)
- `code` (`VARCHAR(32)`, unique, indexed, non-empty check)
- `name` (`VARCHAR(150)`, non-empty check)
- `display_name` (`VARCHAR(100)`, non-empty check)
- `is_active` (`BOOLEAN`, indexed, server default `true`)
- `created_at`, `updated_at` (`TIMESTAMPTZ`)

### 2.2 `students` (Reusable Central Student Master)
Independent of any single examination so students are reused across internal tests, regular exams, and supplementary exams.
- `id` (`UUID`, PK)
- `usn` (`VARCHAR(64)`, unique, indexed, normalized uppercase without whitespace)
- `first_name` (`VARCHAR(100)`), `middle_name` (`VARCHAR(100)`, nullable), `last_name` (`VARCHAR(100)`), `full_name` (`VARCHAR(255)`, indexed)
- `branch_id` (`UUID`, FK -> `branches.id`, `ON DELETE RESTRICT`, indexed)
- `admission_year` (`INTEGER`, indexed, check `1990..2100`)
- `current_academic_year` (`INTEGER`, nullable, check `1..10`)
- `semester` (`INTEGER`, nullable, indexed, check `1..16`)
- `section` (`VARCHAR(16)`, nullable)
- `email` (`VARCHAR(255)`, nullable), `phone` (`VARCHAR(32)`, nullable)
- `is_active` (`BOOLEAN`, indexed, server default `true`), `deactivated_at` (`TIMESTAMPTZ`, nullable — supports soft deactivation without losing audit integrity)
- Composite index: `ix_students_branch_admission_active (branch_id, admission_year, is_active)`
- `created_at`, `updated_at` (`TIMESTAMPTZ`)

### 2.3 `student_imports` & `student_import_rows` (Guided Excel Import Audit)
- `student_imports`: tracks uploaded `.xlsx`/`.xls` file metadata, selected worksheet, JSONB column mapping, chosen conflict policy (`insert_only`, `update_existing`, `skip_existing`), status (`uploaded`, `previewed`, `committed`, `failed`), preview summary counts, final commit counts, and `committed_at`.
- `student_import_rows`: tracks per-row Excel `row_number`, `raw_data` (JSONB), `normalized_data` (JSONB), `normalized_usn` (indexed), `status` (indexed), `action_taken`, `validation_errors` (JSONB list), `warnings` (JSONB list), and optional `student_id` (`FK -> students.id`, `ON DELETE SET NULL`).
- Composite index: `ix_student_import_rows_import_status (import_id, status)`.

---

## 3. Planned Domain Tables (Phases 3–5)

```mermaid
erDiagram
    BRANCHES ||--o{ STUDENTS : categorizes
    STUDENT_IMPORTS ||--o{ STUDENT_IMPORT_ROWS : tracks
    STUDENTS ||--o{ STUDENT_IMPORT_ROWS : links
    BLOCKS ||--o{ ROOMS : contains
    ROOMS ||--o{ ROOM_BENCH_CONFIGURATIONS : defines
    STUDENTS ||--o{ EXAM_REGISTRATIONS : enrolls
    EXAMINATIONS ||--o{ EXAM_SESSIONS : schedules
    EXAM_SESSIONS ||--o{ EXAM_REGISTRATIONS : includes
    EXAM_SESSIONS ||--o{ SEATING_PLANS : generates
    SEATING_PLANS ||--o{ SEAT_ASSIGNMENTS : contains
```

- **Blocks & Rooms (Phase 3)**: `blocks`, `rooms`, `room_bench_configurations` (physical capacity derived from two-seater and three-seater bench counts).
- **Examinations & Seating (Phases 3–4)**: `examinations`, `exam_sessions`, `subjects`, `exam_registrations`, `seating_plans`, `seat_assignments`.

---

## 4. Migration Standards

- All schema changes are managed via Alembic migrations in `backend/alembic/versions/`.
- Never drop or recreate tables containing production/dev student records; write incremental `upgrade()` / `downgrade()` revisions.
