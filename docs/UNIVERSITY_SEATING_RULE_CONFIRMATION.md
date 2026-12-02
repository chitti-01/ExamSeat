# University Seating Rule Confirmation Checklist (`V-01` – `V-10`)

> **Instructions for Examination Office / Controller of Examinations:**  
> Until an item below is formally answered, signed, and dated, ExamSeat treats it as **`UNRESOLVED`** and stamps all seating outputs **`PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED`**.

---

## V-01 — USN Format and Lateral-Entry Handling
- **Question:** Confirm whether all UG, PG, and lateral-entry student USNs follow the 10-digit pattern (e.g., `2082408047` -> branch `208`, admission year `24`, serial `08047`) or require additional regex patterns/prefixes.
- **Current Status:** `UNRESOLVED` *(Inferred 10-digit hypothesis configured in `UsnParserService`)*
- **Why Confirmation Is Required:** Accurate branch and cohort parsing drives student onboarding and seniority grouping.
- **Dependent Algorithm Components:** `UsnParserService` (Phase 2), regular cohort tiering when `by_admission_year_asc` is chosen (`V-02`).
- **Current Safe Behavior:** `UsnParserService` uses configurable `USN_PATTERNS_JSON`; unrecognized/ambiguous USNs are flagged during import review rather than silently misclassified.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-02 — Senior vs. Junior Cohort Definition
- **Question:** Define what constitutes "Senior" vs. "Junior" when students from three or more semesters or backlog candidates appear in the same examination session.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Directly dictates bench role placement across `Senior - Junior - Senior` (3-seater) and `Junior - Senior` (2-seater) patterns.
- **Dependent Algorithm Components:** `regular_allocator.py` (`_partition_senior_junior`), `policy_resolver.py`.
- **Current Safe Behavior:** Defaults provisionally to `neutral_no_role` (interleaving cohorts without fabricating Senior/Junior tier boundaries); optional simulation toggles allow testing semester or admission-year tiering with explicit provisional warnings.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-03 — Same-Branch / Same-Subject Adjacency on Three-Seater Benches
- **Question:** On a three-seater bench (`Senior - Junior - Senior`), clarify whether the two outer `Senior` seats must belong to different branches or different subjects, or whether same-branch sharing is permitted when cohorts are skewed.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Controls anti-malpractice spacing vs. room utilization limits.
- **Dependent Algorithm Components:** `regular_allocator.py` (`_pick_interleaved`, `_pick_from_tier`).
- **Current Safe Behavior:** Defaults provisionally to `avoid_same_branch` (preferring distinct branches and subjects per bench) and emits a `SAME_BRANCH_BENCH_ADJACENCY` conflict whenever skewed cohorts force same-branch benchmates.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-04 — Two-Seater Bench Left/Right Orientation
- **Question:** Confirm whether the two-seater pattern `Junior - Senior` is oriented left-to-right from the invigilator desk (hall front) or from the student's seated perspective.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Determines whether seat `position_index = 1` (`LEFT`) holds `Junior` or `Senior`.
- **Dependent Algorithm Components:** `regular_allocator.py` (`_role_for_slot`), room visualization labels.
- **Current Safe Behavior:** Physical `SeatPosition` records remain neutral (`LEFT`, `RIGHT`); provisional orientation options record `neutral`, `left_junior_right_senior`, or `left_senior_right_junior` in `policy_snapshot`.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-05 — Elective Overflow Handling
- **Question:** When an `ElectiveGroup` student count exceeds the largest available room's active capacity, confirm whether allocation should halt with a conflict (`report_conflict`) or split across rooms/blocks (and minimum split threshold).
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Silent splitting violates university expectations of unified elective invigilation.
- **Dependent Algorithm Components:** `services/elective/elective_allocator.py`, `ElectiveGroup.overflow_policy`.
- **Current Safe Behavior:** Strictly defaults to `report_conflict` — overflowing elective cohorts remain unallocated and generate `ELECTIVE_OVERFLOW_CONFLICT` (`HIGH`) with room suggestions. Splitting occurs only under explicit provisional `split_across_rooms`.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-06 — Multiple Electives per Room
- **Question:** Clarify whether a second non-conflicting `ElectiveGroup` may occupy unused active seats inside a partially filled elective hall.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Determines room packing density and question-paper distribution rules per hall.
- **Dependent Algorithm Components:** `services/elective/elective_allocator.py` (`allow_multiple_electives_per_room`).
- **Current Safe Behavior:** Defaults to `False` (one elective group per room, never silently combining groups); provisional co-location emits `PROVISIONAL_MULTI_ELECTIVE_ROOM` (`MEDIUM`).
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-07 — Bench Traversal & Seat Numbering Convention
- **Question:** Confirm official room traversal sequence (row-major, column-major, or serpentine) and printed seat label format for student notice boards.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Must match physical chalk/sticker numbering inside examination halls.
- **Dependent Algorithm Components:** `seat_selector.py` (`select_room_seats`).
- **Current Safe Behavior:** Configurable per simulation (`row_major` default, `column_major`, `serpentine`) and stored verbatim inside `policy_snapshot`.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-08 — Odd Cohort Counts & Partially Disabled Benches
- **Question:** Define how remaining single seats should be handled when one cohort finishes early or when an active bench has one disabled seat (`seat.is_active == False`).
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Prevents unintended single-branch clustering or unnecessary room waste.
- **Dependent Algorithm Components:** `seat_selector.py` (`partial_bench_policy`), `regular_allocator.py`.
- **Current Safe Behavior:** Defaults to `fill_active_seats` and emits `V-08` advisories when fallback seating occurs; configurable provisional option `skip_partial_benches` skips partially disabled benches cleanly.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-09 — Accessible / Reserved Seating Policy
- **Question:** Specify institutional requirements for reserving ground-floor or front-row benches for differently-abled students, scribes, or medical accommodations.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Automated allocation must not consume accommodation seats prior to manual assignment.
- **Dependent Algorithm Components:** `seat_selector.py` (`reserved_seat_ids`), `constraint_validator.py`.
- **Current Safe Behavior:** Supports explicit `reserved_seat_ids` exclusion in both automated allocation and manual placement guardrails (`V-09`).
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`

---

## V-10 — Official Excel & PDF Notice Templates
- **Question:** Provide institutional headers, university logos, signature footers, columns, and page-break rules required for official Excel workbooks and printable PDF seating charts.
- **Current Status:** `UNRESOLVED`
- **Why Confirmation Is Required:** Phase 5 official exports must conform exactly to Exam Cell stationery and audit formats.
- **Dependent Algorithm Components:** Phase 5 [`report_generator.py`](file:///e:/ExamSeat/backend/app/services/pdf/report_generator.py), [`seating_report_exporter.py`](file:///e:/ExamSeat/backend/app/services/excel/seating_report_exporter.py), and [`report_service.py`](file:///e:/ExamSeat/backend/app/services/report_service.py).
- **Current Safe Behavior:** Phase 5 implements generic institutional official templates (5 PDF report types + 4 Excel workbooks) carrying explicit **`PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED`** banners/watermarks and a mandatory `acknowledge_provisional=true` + justification gate prior to `APPROVED` / `PUBLISHED` sign-off while `V-01`–`V-10` remain `UNRESOLVED`.
- **University Answer:** `____________________________________________________________________`
- **Confirmation Date & Authority:** `_________________________`
