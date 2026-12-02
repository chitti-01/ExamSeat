# ExamSeat — Database Design

## 1. Current Schema Status (Phase 3B Implemented)

- **Database Engine**: PostgreSQL 16 (`postgres:16-alpine` via Docker Compose) with persistent named volume `examseat_pgdata`.
- **ORM Base**: `app.core.database.Base` (SQLAlchemy 2.0 `DeclarativeBase`) configured with deterministic Alembic constraint naming conventions (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`).
- **Alembic Migrations**:
  1. `5ca54df2a55f_create_student_management_tables.py` (Phase 2: `branches`, `students`, `student_imports`, `student_import_rows`)
  2. `6f988bf2b9cb_create_block_room_bench_seat_tables.py` (Phase 3A: `blocks`, `rooms`, `benches`, `seat_positions`)
  3. `d97e8cf2b558_create_examination_subject_session_.py` (Phase 3B: `examinations`, `examination_sessions`, `subjects`, `examination_subjects`, `elective_groups`, `student_eligibilities`, `examination_imports`, `examination_import_rows`)

Seating plan and seat assignment tables remain planned for Phases 4–5 after university rules verification.

---

## 2. Phase 2 & 3A Master Data Tables

- `branches`, `students`, `student_imports`, `student_import_rows`: Reusable student master registry and onboarding history.
- `blocks`, `rooms`, `benches`, `seat_positions`: Reusable campus infrastructure and physical bench/seat layouts with backend-derived capacities.

---

## 3. Phase 3B Examination, Subject & Eligibility Tables

### 3.1 `examinations`
- `id` (`UUID` PK), `code` (`VARCHAR(64)`, unique indexed), `name` (`VARCHAR(200)`, indexed), `exam_type` (configurable `VARCHAR(64)`, indexed — `ia`, `see`, `supplementary`, or custom), `academic_year` (`VARCHAR(32)`), `semester` (nullable `INTEGER`), `start_date`, `end_date` (`end_date >= start_date`), `description`, `status` (`draft`, `scheduled`, `active`, `completed`, `archived`), `is_active`, `archived_at`, timestamps.

### 3.2 `examination_sessions`
- `id` (`UUID` PK), `examination_id` (`FK -> examinations.id` `RESTRICT`), `exam_date`, `session_name`, `session_type` (configurable e.g. `FN`, `AN`, or custom), `start_time`, `end_time` (`end_time > start_time`), `reporting_time` (`<= start_time`), `status`, `is_active`, `instructions`, timestamps.
- Unique constraint: `(examination_id, exam_date, session_type)`.

### 3.3 `subjects`
- Reusable subject catalog decoupled from individual exams: `id`, `code` (unique indexed), `name`, `branch_id` (nullable `FK -> branches.id` `RESTRICT` for cross-branch/elective subjects), `semester`, `category` (`regular`, `elective`), `credits`, `is_active`, `deactivated_at`, timestamps.

### 3.4 `examination_subjects`
- Maps reusable subjects onto an examination and session: `id`, `examination_id`, `subject_id`, `session_id`, `question_paper_code`, `subject_notes`, `is_active`, timestamps.
- Unique constraint: `(examination_id, subject_id)`.

### 3.5 `elective_groups`
- Groups multi-branch elective cohorts: `id`, `examination_id`, `examination_subject_id`, `group_code`, `group_name`, `grouping_policy` (default `same_room_preferred`), `overflow_policy` (default `report_conflict`), `notes`, `is_active`, timestamps.
- Unique constraint: `(examination_id, group_code)`.

### 3.6 `student_eligibilities`
- Decouples examination eligibility from the `students` master table: `id`, `student_id` (`FK -> students.id` `RESTRICT`), `examination_id`, `subject_id`, `examination_subject_id`, `session_id`, `elective_group_id` (nullable `FK -> elective_groups.id` `SET NULL`), `eligibility_status`, `validation_status`, `import_source`, `import_id` (nullable `FK -> examination_imports.id` `SET NULL`), `remarks`, `is_active`, `registered_at`, timestamps.
- Unique constraint: `(student_id, examination_id, subject_id)`.

### 3.7 `examination_imports` & `examination_import_rows`
- Full batch and row-level audit trail for guided Excel eligibility uploads, validation diagnostics, conflict resolution policies, and failed-row error exports.

---

## 4. Entity Relationship Overview

```mermaid
erDiagram
    BRANCHES ||--o{ STUDENTS : categorizes
    BRANCHES ||--o{ SUBJECTS : optionally_associates
    BLOCKS ||--o{ ROOMS : contains
    ROOMS ||--o{ BENCHES : arranges
    BENCHES ||--o{ SEAT_POSITIONS : defines
    EXAMINATIONS ||--o{ EXAMINATION_SESSIONS : schedules
    EXAMINATIONS ||--o{ EXAMINATION_SUBJECTS : maps
    SUBJECTS ||--o{ EXAMINATION_SUBJECTS : reused_in
    EXAMINATION_SESSIONS ||--o{ EXAMINATION_SUBJECTS : hosts
    EXAMINATION_SUBJECTS ||--o{ ELECTIVE_GROUPS : defines
    STUDENTS ||--o{ STUDENT_ELIGIBILITIES : qualifies_for
    EXAMINATION_SUBJECTS ||--o{ STUDENT_ELIGIBILITIES : registers
    ELECTIVE_GROUPS ||--o{ STUDENT_ELIGIBILITIES : groups
    EXAMINATION_IMPORTS ||--o{ EXAMINATION_IMPORT_ROWS : tracks
```
