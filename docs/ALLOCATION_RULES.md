# ExamSeat — Examination Seating Allocation Rules

> **Current Status (Phase 2):** Student Management, Configurable Branch Master, and Configurable USN Parsing are implemented.  
> **Allocation & PDF Generation:** No seating allocation algorithm, elective grouping algorithm, or final examination PDF generation is implemented yet (scheduled for Phases 3–5).

---

## 1. Confirmed Requirements

### 1.1 Bench Seat Patterns (Regular Seating)
- **Three-Seater Benches:** Must follow **`Senior – Junior – Senior`** (left seat: Senior, middle seat: Junior, right seat: Senior).
- **Two-Seater Benches:** Must follow **`Junior – Senior`** (left seat: Junior, right seat: Senior).

### 1.2 Physical Capacity Calculation
- Room seating capacities **must be calculated directly from physical bench configurations** (counts of three-seater and two-seater benches), not entered as disconnected manual numbers.

### 1.3 Separate Regular and Elective Workflows
- **Regular examination allocation** and **elective examination allocation** must use **separate allocation workflows**.

### 1.4 Elective Room Grouping
- All students registered for the **same elective subject** must be allocated **together in one room** whenever room capacity permits.

### 1.5 USN Metadata & Configurable Branch Mapping
- USNs encode **branch** and **admission-year** metadata.
- Branch codes **must never be hardcoded** into application logic; they are stored in the configurable `branches` table (`Branch` master).
- USN pattern interpretation (currently modeled around the unverified `2082408047` hypothesis — see [USN_FORMAT_SPECIFICATION.md](USN_FORMAT_SPECIFICATION.md)) **must remain configurable** and **must never silently assign** an unverified branch or admission year when ambiguous or unrecognized.

### 1.6 Master Data Reusability
- **Student records** (`students` table) and **room/bench configurations** are reusable across multiple examination cycles rather than tied to a single exam.

---

## 2. Rules Requiring University Verification

Before implementing regular and elective allocation in Phases 3–4, the following open items must be formally confirmed with the university:

| ID | Topic | Question / Ambiguity to Verify | Status |
| --- | --- | --- | --- |
| **V-01** | **USN Format & Lateral Entry** | Confirm whether all USNs follow the 10-digit `2082408047` hypothesis (`[3-digit branch][2-digit year][5-digit serial]`) and how lateral-entry/diploma or PG USNs are structured. | Configurable hypothesis implemented in Phase 2; awaiting university confirmation |
| **V-02** | **Senior vs. Junior Definition** | Define "Senior" vs. "Junior" when 3+ semesters/cohorts or backlog students write exams in the same session. | Open |
| **V-03** | **Same-Branch / Same-Subject Adjacency** | On a 3-seater bench (`Senior – Junior – Senior`), specify whether the two Senior seats must differ in branch/subject or only differ from the Junior seat. | Open |
| **V-04** | **Two-Seater Orientation** | Confirm whether `Junior – Senior` is oriented left-to-right from the invigilator desk or student perspective. | Open |
| **V-05** | **Elective Overflow Handling** | Define split policy when an elective exceeds the largest single room capacity. | Open |
| **V-06** | **Multiple Electives per Room** | Clarify whether a second non-conflicting elective can share remaining seats in a partially filled elective room. | Open |
| **V-07** | **Bench Traversal & Seat Numbering** | Define row/column traversal order and printed seat label numbering. | Open |
| **V-08** | **Odd Counts & Partial Benches** | Define placement when one cohort (Senior or Junior) runs out before the other. | Open |
| **V-09** | **Accessible / Reserved Seating** | Confirm rules for reserving ground-floor or front-row seats for special accommodations. | Open |
| **V-10** | **Official Excel & PDF Templates** | Confirm exact layout, university header, signatures, and page breaks for Phase 5 exports. | Open |
