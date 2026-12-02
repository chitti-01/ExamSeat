# ExamSeat — Examination, Session, Subject & Student Eligibility Specification

## 1. Overview

Phase 3B implements the database schema, REST APIs, Excel validation pipeline, and administration UI for:
- **Examinations** (`examinations`): Configurable examination cycles (`ia`, `see`, `supplementary`, or custom types).
- **Examination Sessions** (`examination_sessions`): Date/time slots (`FN`, `AN`, or custom labels) with overlap and date-range validation.
- **Reusable Subject Master** (`subjects`): Cross-examination catalog supporting single-branch regular subjects and multi-branch/open elective subjects (`branch_id = NULL`).
- **Examination–Subject Mapping** (`examination_subjects`): Assigns reusable subjects to specific examinations and sessions.
- **Student Eligibility** (`student_eligibilities`): Examination- and subject-specific student eligibility decoupled from the central `students` master registry.
- **Elective Groups** (`elective_groups`): Multi-branch elective cohorts with branch-wise breakdown and configurable grouping/overflow policies.
- **Guided Eligibility Excel Import** (`examination_imports`, `examination_import_rows`): Strict validation against master `students` records with `.xlsx` error report downloads.

---

## 2. Core Data Integrity & Validation Rules

1. **Examination & Archival Safety**:
   - `end_date >= start_date` enforced at both schema and DB check-constraint levels.
   - Examinations with dependent sessions, mapped subjects, eligibilities, or imports cannot be hard-deleted (`409 Conflict`); use `POST /api/v1/examinations/{id}/archive` or deactivation.
2. **Session Window Integrity**:
   - `end_time > start_time` and `reporting_time <= start_time`.
   - `exam_date` must fall within `[examination.start_date, examination.end_date]`.
   - Duplicate `(examination_id, exam_date, session_type)` and overlapping active time windows on the same date are rejected (`409 Conflict`).
   - Inactive or archived examinations cannot accept new active sessions (`400 BadRequest`).
3. **Reusable Subjects & Safe Mapping**:
   - Duplicate subject `code` rejected (`409 Conflict`).
   - Mapping a session from another examination or an inactive subject/session is rejected (`400 BadRequest`).
   - Removing a subject mapping with active student eligibilities is blocked (`409 Conflict`).
4. **Eligibility Separation**:
   - Duplicate `(student_id, examination_id, subject_id)` rejected (`409 Conflict`).
   - Removing eligibility (`DELETE /api/v1/eligibilities/{id}`) soft-deactivates the eligibility (`eligibility_status = "removed"`) without touching the `students` master table.

---

## 3. Guided Excel Eligibility Import Workflow

1. **Upload** (`POST /api/v1/examination-imports/upload`): Selects Examination, Subject, Session, optional Elective Group, and `.xlsx`/`.xls` workbook (validated for extension, non-emptiness, size limit, and corrupt workbook protection).
2. **Worksheet Inspection** (`GET /api/v1/examination-imports/{id}/worksheets`): Lists worksheets and returns suggested column mapping (`usn`, `student_name`, `branch`, `subject_code`, `eligibility_status`, `remarks`).
3. **Preview & Validation** (`POST /api/v1/examination-imports/{id}/preview`):
   - **USN is the primary identifier**.
   - **Unknown USNs are rejected** and **never auto-create** Student master records.
   - **Inactive master students are rejected**.
   - **Duplicate USNs within the Excel file** and **duplicate existing eligibility records** are flagged.
   - **Subject code mismatches** are rejected; **branch mismatches** are surfaced with counts and warnings (while permitting multi-branch cohorts in elective/cross-branch subjects).
   - **Master student records are never modified** during eligibility import.
4. **Commit** (`POST /api/v1/examination-imports/{id}/commit`): Executes atomically inside a database transaction (`insert_only`, `skip_existing`, `update_existing`) with full rollback on database failure.
5. **History & Error Export**: `GET /api/v1/examination-imports` and `GET /api/v1/examination-imports/{id}/errors?format=xlsx`.

---

## 4. Future Seating Engine Integration Points (Phase 4)

The future regular and elective seating engines will consume:
- `ExaminationSession` -> target date & time window
- `ExaminationSubject` -> subjects scheduled in that session
- `StudentEligibility` (`is_active = True`, `eligibility_status = 'eligible'`) -> verified candidate list per subject
- `ElectiveGroup` -> `grouping_policy` & `overflow_policy` for multi-branch elective room assignment
- `Room` / `Bench` / `SeatPosition` (from Phase 3A) -> physical seating inventory and backend-calculated capacities.
