# ExamSeat — Examination Seating Allocation Rules

> **Current Status (Phase 3A):** Physical Blocks, Rooms, Benches, and SeatPositions are implemented.  
> **Allocation & PDF Generation:** No regular or elective seating allocation algorithm is implemented yet. Physical room layouts store **physical positions only** (`position_index`, `position_label`, `seat_number`), never hardcoded Senior/Junior roles.

---

## 1. Confirmed Requirements

### 1.1 Bench Seat Patterns (Future Regular Allocation Policy)
- **Three-Seater Benches:** Must follow **`Senior – Junior – Senior`** (position 1 / LEFT: Senior, position 2 / MIDDLE: Junior, position 3 / RIGHT: Senior).
- **Two-Seater Benches:** Must follow **`Junior – Senior`** (position 1 / LEFT: Junior, position 2 / RIGHT: Senior).
- **Architectural Separation:** Physical `SeatPosition` records remain exam-agnostic; Senior/Junior role mapping belongs exclusively to the Phase 3B allocation policy layer.

### 1.2 Physical Capacity Calculation (Implemented in Phase 3A)
- Room seating capacities **are calculated strictly on the backend** from physical `Bench` and `SeatPosition` records:
  - `calculated_capacity = count of active SeatPositions on active Benches`
- Mixed configurations (e.g., 20 three-seater benches + 10 two-seater benches = 80 seats, minus disabled seats) are natively supported.

### 1.3 Separate Regular and Elective Workflows
- **Regular examination allocation** and **elective examination allocation** must use **separate allocation workflows**.

### 1.4 Elective Room Grouping
- All students registered for the **same elective subject** must be allocated **together in one room** whenever room capacity permits.

### 1.5 USN Metadata & Configurable Branch Mapping
- Branch codes live in the configurable `branches` table (`Branch` master).
- USN pattern interpretation (`2082408047` hypothesis) remains configurable via `UsnParserService`.

### 1.6 Master Data Reusability
- **Student records** (`students`) and **Block/Room/Bench layouts** (`blocks`, `rooms`, `benches`, `seat_positions`) are reusable master data across multiple examinations.

---

## 2. Rules Requiring University Verification

| ID | Topic | Question / Ambiguity to Verify | Status |
| --- | --- | --- | --- |
| **V-01** | **USN Format & Lateral Entry** | Confirm whether all USNs follow the 10-digit `2082408047` hypothesis and how lateral-entry/PG USNs are structured. | Configurable hypothesis in Phase 2; awaiting confirmation |
| **V-02** | **Senior vs. Junior Definition** | Define "Senior" vs. "Junior" when 3+ semesters/cohorts or backlog students write exams in the same session. | Open |
| **V-03** | **Same-Branch / Same-Subject Adjacency** | On a 3-seater bench (`Senior – Junior – Senior`), specify whether the two Senior seats must differ in branch/subject. | Open |
| **V-04** | **Two-Seater Orientation** | Confirm whether `Junior – Senior` is oriented left-to-right from the invigilator desk or student perspective. | Open (physical `LEFT`/`RIGHT` stored neutrally in Phase 3A) |
| **V-05** | **Elective Overflow Handling** | Define split policy when an elective exceeds the largest single room capacity. | Open |
| **V-06** | **Multiple Electives per Room** | Clarify whether a second non-conflicting elective can share remaining seats in a partially filled elective room. | Open |
| **V-07** | **Bench Traversal & Seat Numbering** | Confirm default row/column traversal order and printed seat numbering conventions across halls. | Open (`row_number`, `column_number`, `seat_number` configurable in Phase 3A) |
| **V-08** | **Odd Counts & Partial Benches** | Define placement when one cohort runs out before the other or when individual seats are disabled. | Open |
| **V-09** | **Accessible / Reserved Seating** | Confirm rules for reserving ground-floor or front-row benches/seats for special accommodations. | Open |
| **V-10** | **Official Excel & PDF Templates** | Confirm exact layout, headers, signatures, and page breaks for Phase 5 exports. | Open |
