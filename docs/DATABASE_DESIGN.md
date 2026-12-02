# ExamSeat — Database Design

## 1. Phase 1 Foundation Status

In **Phase 1**, the PostgreSQL infrastructure and SQLAlchemy/Alembic foundation are established without creating unverified domain tables prematurely:

- **Database Engine**: PostgreSQL 16 (`postgres:16-alpine` via Docker Compose) with persistent named volume `examseat_pgdata`.
- **ORM Base**: `app.core.database.Base` (SQLAlchemy 2.0 `DeclarativeBase`) configured with deterministic Alembic-friendly constraint naming conventions (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`).
- **Shared Mixin**: `app.models.base.TimestampMixin` (`created_at`, `updated_at` with timezone-aware timestamps).
- **Migrations**: Alembic configured in `backend/alembic/` resolving connection URLs dynamically from environment settings (`DATABASE_URL` or `POSTGRES_*`) with `compare_type=True`.

Domain tables described in Section 2 will be introduced in **Phase 2** via versioned Alembic migrations once university rules and Excel schemas are verified.

---

## 2. Planned Domain Data Model (Phase 2+)

The schema separates **reusable institutional master data** from **per-examination transactional data** so students, rooms, and bench layouts never need to be re-entered across examination cycles.

### 2.1 Reusable Master Data

1. **`usn_branch_mappings`**
   - Maps university-approved branch codes extracted from USNs (e.g., `CS`, `IS`, `EC`) to canonical department names and degree programs.
   - Prevents hardcoding university-specific USN parsing rules in application code.
2. **`students`**
   - `id` (PK), `usn` (unique, indexed), `full_name`, `branch_code` (FK / mapped), `admission_year`, `current_semester`, `is_active`, timestamps.
   - Reusable across internal tests, semester-end regular exams, and supplementary exams.
3. **`blocks`**
   - `id` (PK), `code` (unique), `name`, `description`, timestamps.
4. **`rooms`**
   - `id` (PK), `block_id` (FK -> `blocks.id`), `room_code` (unique within block), `floor`, `is_available`, timestamps.
5. **`room_bench_configurations`**
   - `id` (PK), `room_id` (FK -> `rooms.id`), `bench_type` (`TWO_SEATER` | `THREE_SEATER`), `bench_count`, `row_count`, `column_count`, timestamps.
   - **Derived Capacity Rule**: Physical room capacity is always calculated from bench configurations (`2 * two_seater_count + 3 * three_seater_count` under standard occupancy, or policy-adjusted effective seating capacity during regular paired allocation), never entered as an arbitrary manual integer disconnected from physical benches.

### 2.2 Examination Cycle & Allocation Data

6. **`examinations`**
   - `id` (PK), `name`, `academic_term`, `exam_category` (`REGULAR` | `ELECTIVE` | `MIXED`), `status`, timestamps.
7. **`exam_sessions`**
   - `id` (PK), `examination_id` (FK), `exam_date`, `session_slot` (`MORNING` | `AFTERNOON`), `start_time`, `end_time`, timestamps.
8. **`subjects`**
   - `id` (PK), `subject_code` (unique), `title`, `is_elective`, `semester`, timestamps.
9. **`exam_registrations`**
   - Links `exam_session_id`, `student_id`, `subject_id`, and `registration_type` (`REGULAR` | `ELECTIVE`).
   - Enforces uniqueness per `(exam_session_id, student_id, subject_id)`.
10. **`seating_plans`**
    - `id` (PK), `exam_session_id` (FK), `workflow_type` (`REGULAR` | `ELECTIVE`), `version_number`, `status` (`DRAFT` | `FINALIZED`), `generated_at`, timestamps.
11. **`seat_assignments`**
    - `id` (PK), `seating_plan_id` (FK), `room_id` (FK), `student_id` (FK), `subject_id` (FK), `bench_number`, `seat_position` (`LEFT` | `MIDDLE` | `RIGHT`), `role_tag` (`SENIOR` | `JUNIOR` | `ELECTIVE`), timestamps.
    - Guarantees no student is assigned more than once per `seating_plan_id` and no `(room_id, bench_number, seat_position)` is double-booked within a plan.

---

## 3. Entity Relationship Overview

```mermaid
erDiagram
    BLOCKS ||--o{ ROOMS : contains
    ROOMS ||--o{ ROOM_BENCH_CONFIGURATIONS : defines
    STUDENTS ||--o{ EXAM_REGISTRATIONS : enrolls
    EXAMINATIONS ||--o{ EXAM_SESSIONS : schedules
    EXAM_SESSIONS ||--o{ EXAM_REGISTRATIONS : includes
    SUBJECTS ||--o{ EXAM_REGISTRATIONS : covers
    EXAM_SESSIONS ||--o{ SEATING_PLANS : generates
    SEATING_PLANS ||--o{ SEAT_ASSIGNMENTS : contains
    ROOMS ||--o{ SEAT_ASSIGNMENTS : hosts
    STUDENTS ||--o{ SEAT_ASSIGNMENTS : occupies
```

---

## 4. Migration & Naming Standards

- Every schema change after Phase 1 must be authored as an explicit Alembic migration in `backend/alembic/versions/`.
- All foreign keys and unique constraints follow `NAMING_CONVENTION` in `app/core/database.py` so downgrades and constraint alterations remain deterministic across environments.
- Before creating the initial domain migration in Phase 2, verify all open schema items listed in `docs/ALLOCATION_RULES.md`.
