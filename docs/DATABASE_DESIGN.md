# ExamSeat — Database Design

## 1. Current Schema Status (Phase 4 Implemented)

- **Database Engine**: PostgreSQL 16 (`postgres:16-alpine` via Docker Compose) with persistent named volume `examseat_pgdata`.
- **ORM Base**: `app.core.database.Base` (SQLAlchemy 2.0 `DeclarativeBase`) configured with deterministic Alembic constraint naming conventions (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`).
- **Alembic Migrations**:
  1. `5ca54df2a55f_create_student_management_tables.py` (Phase 2: `branches`, `students`, `student_imports`, `student_import_rows`)
  2. `6f988bf2b9cb_create_block_room_bench_seat_tables.py` (Phase 3A: `blocks`, `rooms`, `benches`, `seat_positions`)
  3. `d97e8cf2b558_create_examination_subject_session_.py` (Phase 3B: `examinations`, `examination_sessions`, `subjects`, `examination_subjects`, `elective_groups`, `student_eligibilities`, `examination_imports`, `examination_import_rows`)
  4. `886944e3e2f8_create_seating_allocation_tables.py` (Phase 4: `allocation_policy_rules`, `seating_allocations`, `seating_assignments`, `allocation_conflicts`, `allocation_audit_logs`)

Official printable PDF/Excel export templates remain scheduled for Phase 5 (`V-10`).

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

## 4. Phase 4 Seating Allocation, Policy, Conflict & Audit Tables

### 4.1 `allocation_policy_rules`
- Central governance catalog tracking `R-01`..`R-06` and `V-01`..`V-10`: `id`, `rule_id` (unique indexed), `rule_name`, `classification` (`CONFIRMED`, `INFERRED`, `CONFIGURABLE`, `UNRESOLVED`), `configured_value` (`JSONB` / `JSON`), `description`, `confirmation_status` (`confirmed`, `unconfirmed`, `pending_university_review`), `source_or_justification`, `is_active`, timestamps.

### 4.2 `seating_allocations`
- Versioned allocation runs: `id`, `examination_session_id` (`FK -> examination_sessions.id` `RESTRICT`), `allocation_name`, `allocation_type` (`regular`, `elective`, `combined`), `version_number` (`>= 1`), `supersedes_allocation_id` (self-referential `FK -> seating_allocations.id` `SET NULL`), `status` (`DRAFT`, `GENERATING`, `GENERATED`, `REVIEW_REQUIRED`, `APPROVED`, `PUBLISHED`, `ARCHIVED`, `FAILED`), `policy_snapshot` (`JSONB` / `JSON`), `provisional_label`, student/seat/room/conflict counters, `is_provisional`, `created_by`, `approved_by`, `approved_at`, `published_by`, `published_at` (added in migration `a3b9c4e1f702`), `notes`, timestamps.
- Unique constraint: `(examination_session_id, allocation_type, version_number)`.
- Composite index: `(examination_session_id, status)`.

### 4.3 `seating_assignments`
- Physical seat placements: `id`, `allocation_id` (`FK -> seating_allocations.id` `CASCADE`), `student_id` (`FK -> students.id` `RESTRICT`), `examination_subject_id` (`FK -> examination_subjects.id` `RESTRICT`), `elective_group_id` (nullable `FK -> elective_groups.id` `SET NULL`), `room_id`, `bench_id`, `seat_position_id`, `assignment_order` (`>= 1`), `assignment_status` (`assigned`, `reassigned`, `swapped`, `reserved`), `seat_role_hint`, `is_manual_override`, `override_reason`, timestamps.
- Hard uniqueness constraints: `uq_seating_assignments_allocation_seat (allocation_id, seat_position_id)` and `uq_seating_assignments_allocation_student (allocation_id, student_id)`.
- Composite indexes: `(allocation_id, room_id)` and `(allocation_id, bench_id)`.

### 4.4 `allocation_conflicts`
- Conflict and unresolved rule disclosures per run: `id`, `allocation_id` (`FK -> seating_allocations.id` `CASCADE`), `conflict_code`, `severity` (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFORMATIONAL`), `rule_id`, `message`, `recommended_resolution`, `affected_student_ids`, `affected_room_ids`, `affected_seat_ids`, `resolution_status` (`open`, `acknowledged`, `resolved`, `dismissed`), `resolution_notes`, `resolved_at`, timestamps.

### 4.5 `allocation_audit_logs`
- Immutable history log: `id`, `allocation_id` (`FK -> seating_allocations.id` `CASCADE`), `actor_user_id` (`FK -> users.id` `SET NULL`, nullable, added in `a3b9c4e1f702`), `action`, `entity_type`, `entity_id`, `old_value`, `new_value`, `reason`, `performed_by`, `created_at`.
- Composite index: `(allocation_id, created_at)`.

---

## 5. Phase 5 Authentication, RBAC, Report & System Audit Tables (Migration `a3b9c4e1f702`)

### 5.1 `users`
- Staff authentication and RBAC accounts: `id`, `username` (unique indexed), `email` (unique indexed), `full_name`, `password_hash` (salted `scrypt`), `role` (`SUPER_ADMIN`, `EXAM_CONTROLLER`, `ADMIN`, `INVIGILATOR`, `VIEWER`), `is_active`, `token_version` (integer counter incremented on logout/role-change/deactivation to revoke active JWTs), `assigned_room_ids` (`JSON` list of UUID strings scoping `INVIGILATOR` access), `last_login_at`, `deactivated_at`, timestamps.

### 5.2 `system_audit_logs`
- Global immutable operational audit log: `id`, `actor_user_id` (`FK -> users.id` `SET NULL`, nullable), `actor_username`, `actor_role`, `action`, `entity_type`, `entity_id`, `old_value`, `new_value`, `reason`, `ip_address`, `created_at` (indexed for chronological audit queries).

### 5.3 `generated_reports`
- Persistent metadata index of generated official PDF and Excel exports: `id`, `allocation_id` (`FK -> seating_allocations.id` `CASCADE`), `examination_id` (`FK -> examinations.id` `RESTRICT`), `examination_session_id` (`FK -> examination_sessions.id` `RESTRICT`), `report_type` (5 PDF types + 4 XLSX types), `file_format` (`pdf` | `xlsx`), `file_name`, `stored_file_path`, `file_size_bytes`, `row_count`, `room_id`, `student_id`, `orientation` (`portrait` | `landscape`), `is_provisional`, `provisional_label`, `allocation_version`, `allocation_status`, `institution_name`, `status`, `generated_by_user_id`, `generated_by_username`, timestamps.

---

## 6. Entity Relationship Overview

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
    EXAMINATION_SESSIONS ||--o{ SEATING_ALLOCATIONS : runs
    SEATING_ALLOCATIONS ||--o{ SEATING_ALLOCATIONS : supersedes
    SEATING_ALLOCATIONS ||--o{ SEATING_ASSIGNMENTS : contains
    STUDENTS ||--o{ SEATING_ASSIGNMENTS : seated_as
    EXAMINATION_SUBJECTS ||--o{ SEATING_ASSIGNMENTS : writes
    SEAT_POSITIONS ||--o{ SEATING_ASSIGNMENTS : occupies
    SEATING_ALLOCATIONS ||--o{ ALLOCATION_CONFLICTS : reports
    SEATING_ALLOCATIONS ||--o{ ALLOCATION_AUDIT_LOGS : audits
    SEATING_ALLOCATIONS ||--o{ GENERATED_REPORTS : exports
    USERS ||--o{ SYSTEM_AUDIT_LOGS : records
    USERS ||--o{ GENERATED_REPORTS : generates
    USERS ||--o{ ALLOCATION_AUDIT_LOGS : performs
```
