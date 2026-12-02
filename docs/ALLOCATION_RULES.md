# ExamSeat — Examination Seating Allocation Rules

> **Phase 1 Status:** No allocation algorithm or PDF generation logic is implemented in Phase 1.  
> This document explicitly separates **confirmed university requirements** from **rules requiring formal verification** before implementing the allocation engines in Phases 3 and 4.

---

## 1. Confirmed Requirements

The following domain rules are confirmed and form the non-negotiable baseline for ExamSeat:

### 1.1 Bench Seat Patterns (Regular Seating)
- **Three-Seater Benches:** Must follow the pattern **`Senior – Junior – Senior`** (left seat: Senior, middle seat: Junior, right seat: Senior).
- **Two-Seater Benches:** Must follow the pattern **`Junior – Senior`** (left seat: Junior, right seat: Senior).

### 1.2 Physical Capacity Calculation
- Room seating capacities **must be calculated directly from physical bench configurations** (counts of three-seater benches and two-seater benches per room), rather than relying on arbitrary manual capacity overrides.

### 1.3 Separate Regular and Elective Workflows
- **Regular examination allocation** and **elective examination allocation** must use **separate allocation workflows** and must not be conflated into a single heuristic pass.

### 1.4 Elective Room Grouping
- All students registered for the **same elective subject** must be allocated **together in one room** whenever room capacity permits.

### 1.5 USN Metadata Extraction
- University Seat Numbers (USNs) encode **branch** and **admission-year** information.
- Decoding USNs **must rely on a university-approved mapping configuration** rather than unverified hardcoded regex assumptions.

### 1.6 Master Data Reusability
- **Student records** and **block/room/bench configurations** must be stored as **reusable master data** across multiple examination cycles rather than duplicated per exam upload.

---

## 2. Rules Requiring University Verification

Before writing production allocation logic in Phases 3–4, the following open questions must be confirmed with the university Controller of Examinations:

| ID | Topic | Question / Ambiguity to Verify | Impact |
| --- | --- | --- | --- |
| **V-01** | **USN Format & Lateral Entry** | What is the exact USN character format across all programs (UG, PG, lateral-entry/diploma students where admission year differs from regular cohort)? | Affects Senior/Junior classification and USN parser mapping. |
| **V-02** | **Senior vs. Junior Definition** | How are "Senior" and "Junior" defined when more than two semesters/cohorts write exams in the same session (e.g., Sem 3 + Sem 5 + Sem 7, or backlog students)? | Determines pairing eligibility and queue partitioning. |
| **V-03** | **Same-Branch / Same-Subject Adjacency** | On a 3-seater bench (`Senior – Junior – Senior`), can the two Senior students be from the same branch/subject, or must left and right Seniors also differ? What if only one cohort is large? | Governs strictness of seat assignment constraints and fallback rules. |
| **V-04** | **Two-Seater Left/Right Orientation** | Is `Junior – Senior` fixed left-to-right from the invigilator's view or from the student's facing direction? | Must match printed room diagrams and PDF charts. |
| **V-05** | **Elective Overflow Handling** | When an elective's registered count exceeds the largest available single room, how should the cohort be split (contiguous USN range, balanced split, or smallest excess)? | Required for deterministic elective room assignment. |
| **V-06** | **Multiple Electives per Room** | If an elective only fills part of a room (e.g., 25 of 60 seats), must the remaining seats stay empty, or can a second non-conflicting elective share the room? | Impacts room utilization vs. isolation requirements. |
| **V-07** | **Bench Traversal & Seat Numbering** | In what order are benches traversed (column-by-column snake, row-by-row left-to-right) and how are seat numbers labeled on notice boards? | Determines printed PDF chart layout and student lookup sheets. |
| **V-08** | **Odd Counts & Partial Benches** | When Senior or Junior cohorts are exhausted mid-allocation, are remaining students seated on partially occupied benches, or moved to buffer rooms? | Prevents invalid half-filled or unseated edge cases. |
| **V-09** | **Reserved / Accessible Seating** | Are specific ground-floor rooms or front-row benches reserved for differently-abled students or special accommodations? | Needs explicit exclusion/pinning flags before allocation runs. |
| **V-10** | **Official Excel & PDF Templates** | What exact columns, headers, university crests, signatures, and page breaks are required in final Excel workbooks and ReportLab PDFs? | Required before Phase 5 report generation. |

---

## 3. Governance Rule

No heuristic or "best-guess" university policy from the open verification table above may be silently assumed in code. Every verified rule must be recorded in this document and backed by automated tests when implemented in Phases 3–5.
