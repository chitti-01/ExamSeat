# ExamSeat — Examination Seating Allocation Rules

> **Current Status (Phase 5 Finalized Architecture):** Deterministic regular & elective seating allocation engines, preview-before-commit workflow, policy governance (`allocation_policy_rules`), conflict detection, manual adjustments with audit trail, RBAC-gated Approval/Publishing workflow, manual edit lock on `PUBLISHED` runs, and 9 official PDF/Excel exports are implemented.
> **Provisional Safeguard:** Any run executed while `V-01`–`V-10` remain `UNRESOLVED` is stamped **`PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED`**, requires explicit `acknowledge_provisional=true` + reason before `APPROVED`, embeds provisional notices in every exported PDF/Excel artifact, and locks manual edits once `PUBLISHED` (`status=PUBLISHED` requires regenerating a new version for changes).

---

## 1. Rule Classification Framework

Every seating-related rule in ExamSeat is strictly classified into one of four states:
- **CONFIRMED**: Formally specified university requirement ready for implementation.
- **INFERRED**: Operational interpretation implied by partial context; must never be silently treated as confirmed.
- **CONFIGURABLE**: Parameterized in database/config so university variations require zero code rewrites.
- **UNRESOLVED**: Requires explicit confirmation from the university Controller of Examinations before implementing allocation algorithms.

---

## 2. Confirmed & Configurable Rules (Implemented Infrastructure)

| Rule | Classification | Implementation in ExamSeat |
| --- | --- | --- |
| Three-seater bench pattern: `Senior – Junior – Senior` | **CONFIRMED** (Pattern) / **UNRESOLVED** (Pairing details V-02, V-03) | Physical 3-seat positions `(1, 2, 3)` stored without hardcoded roles (`SeatPosition`); allocation policy layer deferred to Phase 4. |
| Two-seater bench pattern: `Junior – Senior` | **CONFIRMED** (Pattern) / **UNRESOLVED** (Orientation V-04) | Physical 2-seat positions `(1, 2)` stored neutrally (`SeatPosition`). |
| Room capacity derived from physical bench configurations | **CONFIRMED** | Backend `calculate_room_capacity()` counts active `SeatPosition`s on active `Bench`es. |
| Separate regular and elective allocation workflows | **CONFIRMED** | `Subject.category`, `ElectiveGroup`, and separate service packages (`services/allocation/` vs `services/elective/`). |
| Elective students grouped together when capacity permits | **CONFIRMED** (Goal) / **CONFIGURABLE** (Scope & Overflow V-05, V-06) | `ElectiveGroup` stores `grouping_policy` (`same_room_preferred`) and `overflow_policy` (`report_conflict` default). |
| Reusable Student, Room, and Subject master data | **CONFIRMED** | `students`, `rooms`, and `subjects` tables decoupled from individual exams via `student_eligibilities` and `examination_subjects`. |
| Examination eligibility separate from Student master | **CONFIRMED** | `student_eligibilities` links students per exam & subject; unknown USNs in eligibility Excel uploads never auto-create master students. |
| Configurable Branch & Examination Types & Session Labels | **CONFIGURABLE** | `branches` table, `Examination.exam_type`, `ExaminationSession.session_type`, `USN_PATTERNS_JSON`. |
| USN `2082408047` (`208` branch, `24` year, `08047` serial) | **INFERRED / CONFIGURABLE** | Configurable hypothesis in `UsnParserService`; requires university confirmation (`V-01`). |

---

## 3. Unresolved University Decisions (`V-01` – `V-10`)

| ID | Topic | Question Requiring University Confirmation | Classification |
| --- | --- | --- | --- |
| **V-01** | **USN Format & Lateral Entry** | Confirm whether all UG/PG/lateral-entry USNs follow the 10-digit `2082408047` pattern or require multiple regex patterns. | **UNRESOLVED** (Configurable in `UsnParserService`) |
| **V-02** | **Senior vs. Junior Definition** | Define "Senior" vs. "Junior" when 3+ semesters or backlog students write exams in the same session. | **UNRESOLVED** |
| **V-03** | **Same-Branch / Same-Subject Adjacency** | On a 3-seater bench (`Senior – Junior – Senior`), clarify whether the two Senior seats must differ in branch/subject. | **UNRESOLVED** |
| **V-04** | **Two-Seater Left/Right Orientation** | Confirm whether `Junior – Senior` is oriented left-to-right from the invigilator desk or student perspective. | **UNRESOLVED** |
| **V-05** | **Elective Overflow Handling** | Confirm whether overflowing elective cohorts report a hard conflict (`report_conflict`) or split across rooms/blocks (`V-05`). | **UNRESOLVED** (`report_conflict` default in `ElectiveGroup`) |
| **V-06** | **Multiple Electives per Room** | Clarify whether a second non-conflicting elective can occupy remaining seats in a partially filled room. | **UNRESOLVED** |
| **V-07** | **Bench Traversal & Seat Numbering** | Define row/column traversal order and printed seat label conventions. | **UNRESOLVED** |
| **V-08** | **Odd Counts & Partial Benches** | Define placement rules when one cohort runs out or benches have disabled individual seats. | **UNRESOLVED** |
| **V-09** | **Accessible / Reserved Seating** | Confirm policy for reserving ground-floor or front-row seats for special accommodations. | **UNRESOLVED** |
| **V-10** | **Official Excel & PDF Templates** | Confirm institutional headers, signatures, columns, and page-break layout for Phase 5 exports. | **UNRESOLVED** |
