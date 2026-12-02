# ExamSeat — Database Design

## 1. Current Schema Status (Phase 3A Implemented)

- **Database Engine**: PostgreSQL 16 (`postgres:16-alpine` via Docker Compose) with persistent named volume `examseat_pgdata`.
- **ORM Base**: `app.core.database.Base` (SQLAlchemy 2.0 `DeclarativeBase`) configured with deterministic Alembic constraint naming conventions (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`).
- **Alembic Migrations**:
  1. `5ca54df2a55f_create_student_management_tables.py` (Phase 2: `branches`, `students`, `student_imports`, `student_import_rows`)
  2. `6f988bf2b9cb_create_block_room_bench_seat_tables.py` (Phase 3A: `blocks`, `rooms`, `benches`, `seat_positions`)

Examination scheduling, seating plans, and seat assignments remain planned for Phases 3B–4.

---

## 2. Phase 2 Tables (Student Management)

- `branches`: Configurable academic branch codes (`code`, `name`, `display_name`, `is_active`).
- `students`: Central reusable student master (`usn`, `first_name`, `middle_name`, `last_name`, `full_name`, `branch_id`, `admission_year`, `current_academic_year`, `semester`, `section`, `email`, `phone`, `is_active`, `deactivated_at`).
- `student_imports` & `student_import_rows`: Guided Excel import batch audit and row-level diagnostics.

---

## 3. Phase 3A Tables (Physical Infrastructure: Blocks, Rooms, Benches & Seat Positions)

### 3.1 `blocks`
University buildings housing examination halls.
- `id` (`UUID`, PK)
- `code` (`VARCHAR(32)`, unique, indexed, non-empty check)
- `name` (`VARCHAR(150)`, non-empty check)
- `description` (`TEXT`, nullable), `location` (`VARCHAR(200)`, nullable)
- `is_active` (`BOOLEAN`, indexed, default `true`)
- `created_at`, `updated_at` (`TIMESTAMPTZ`)

### 3.2 `rooms`
Physical examination rooms belonging to a Block.
- `id` (`UUID`, PK)
- `block_id` (`UUID`, FK -> `blocks.id`, `ON DELETE RESTRICT`, indexed)
- `room_number` (`VARCHAR(32)`), `room_name` (`VARCHAR(150)`, nullable)
- `floor_number` (`INTEGER`, indexed, check `-5..100`)
- `room_type` (`VARCHAR(50)`, indexed, default `'classroom'`)
- `is_active` (`BOOLEAN`, indexed, default `true`), `deactivated_at` (`TIMESTAMPTZ`, nullable)
- `notes` (`TEXT`, nullable)
- Unique constraint: `uq_rooms_block_id_room_number (block_id, room_number)`
- Composite index: `ix_rooms_block_floor_active (block_id, floor_number, is_active)`
- Notice: **no stored manual capacity column** — room capacity is always derived from `benches` and `seat_positions`.

### 3.3 `benches`
Individual physical benches inside a Room, supporting mixed layouts and future bench types.
- `id` (`UUID`, PK)
- `room_id` (`UUID`, FK -> `rooms.id`, `ON DELETE CASCADE`, indexed)
- `bench_number` (`VARCHAR(32)`), `bench_type` (`VARCHAR(32)`, indexed — `'three_seater'`, `'two_seater'`, extensible)
- `seat_count` (`INTEGER`, check `1..10`)
- `row_number` (`INTEGER`, check `>= 1`), `column_number` (`INTEGER`, check `>= 1`)
- `is_active` (`BOOLEAN`, indexed, default `true`), `notes` (`TEXT`, nullable)
- Unique constraints:
  - `uq_benches_room_id_bench_number (room_id, bench_number)`
  - `uq_benches_room_id_row_column (room_id, row_number, column_number)`
- Composite index: `ix_benches_room_active (room_id, is_active)`

### 3.4 `seat_positions`
Individual physical seating slots on each bench.
- `id` (`UUID`, PK)
- `bench_id` (`UUID`, FK -> `benches.id`, `ON DELETE CASCADE`, indexed)
- `position_index` (`INTEGER`, check `1..10`)
- `position_label` (`VARCHAR(32)`, e.g. `'LEFT'`, `'MIDDLE'`, `'RIGHT'`)
- `seat_number` (`VARCHAR(64)`)
- `is_active` (`BOOLEAN`, indexed, default `true`)
- Unique constraint: `uq_seat_positions_bench_id_position_index (bench_id, position_index)`

---

## 4. Entity Relationship Overview

```mermaid
erDiagram
    BRANCHES ||--o{ STUDENTS : categorizes
    STUDENT_IMPORTS ||--o{ STUDENT_IMPORT_ROWS : tracks
    STUDENTS ||--o{ STUDENT_IMPORT_ROWS : links
    BLOCKS ||--o{ ROOMS : contains
    ROOMS ||--o{ BENCHES : arranges
    BENCHES ||--o{ SEAT_POSITIONS : defines
```

---

## 5. Migration Standards

- All schema changes are managed incrementally via Alembic migrations in `backend/alembic/versions/`.
- Never drop or recreate existing tables when adding new domain modules.
