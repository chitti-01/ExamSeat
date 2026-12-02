# ExamSeat — Seating Allocation Engine Architecture (Phase 4)

> **Governance Notice:** Any allocation executed while university rules `V-01` through `V-10` remain `UNRESOLVED` is explicitly stamped **`PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED`** and transitions on commit to `REVIEW_REQUIRED`.

---

## 1. Allocation Architecture

The deterministic allocation engine is strictly decoupled from FastAPI routes and lives under:
- `backend/app/services/allocation/`:
  - `allocation_orchestrator.py`: Coordinates readiness checks, non-persisting previews, versioned commits, regeneration, manual seat overrides, conflict resolution updates, audit logging, and dashboard stats.
  - `policy_resolver.py`: Seeds and resolves confirmed rules (`R-01`–`R-06`) and unresolved university decisions (`V-01`–`V-10`) into immutable `policy_snapshot` payloads.
  - `room_selector.py`: Loads active `Block` and `Room` records with benches/seats, computes live physical capacity, and orders rooms deterministically.
  - `seat_selector.py`: Flattens active `SeatPosition` entities on active `Bench`es using configurable traversal (`row_major`, `column_major`, `serpentine`), skipping inactive or reserved seats (`V-09`) and optionally partial benches (`V-08`).
  - `regular_allocator.py`: Deterministic regular-subject placement engine.
  - `elective_allocator.py` / `services/elective/elective_allocator.py`: Deterministic group-aware elective placement engine.
  - `constraint_validator.py`: Centralized 14-point pre-allocation and manual-override validation.
  - `conflict_detector.py`: Deduplicates, ranks (`CRITICAL` -> `INFORMATIONAL`), and formats conflicts & unresolved rule advisories.
  - `allocation_preview.py`: Builds room-wise, bench-wise, and seat-level JSON matrices from either in-memory plans or committed `SeatingAssignment` rows.
  - `allocation_persistence.py`: Transactional persistence layer including atomic two-seat swap handling and database constraint translation.
  - `allocation_audit.py`: Appends immutable `AllocationAuditLog` records inside the active transaction.

---

## 2. Regular Allocation Workflow

1. Validate session active status and subject mappings.
2. Filter active, validated `StudentEligibility` candidates for active `Student` master records belonging to `regular` subjects.
3. Exclude duplicate session eligibility records cleanly with a `HIGH` conflict notice.
4. Sort candidates deterministically by `(semester, admission_year, branch_code, subject_code, usn, student_id)`.
5. Interleave cohorts across `(branch_code, subject_code)` queues or partition into provisional Senior/Junior tiers ONLY when `senior_junior_rule` is explicitly chosen (`by_semester_desc` / `by_admission_year_asc`), preserving neutral placement by default (`V-02`).
6. Populate physical `SeatPosition` slots respecting three-seater (`Senior - Junior - Senior`) and two-seater (`Junior - Senior`) patterns (`R-01`, `R-02`) and branch adjacency preferences (`V-03`, `V-04`).
7. Emit explicit conflicts for insufficient capacity (`REGULAR_INSUFFICIENT_CAPACITY`), uneven cohort fallback (`V-08`), or same-branch bench sharing (`V-03`).

---

## 3. Elective Allocation Workflow

1. Identify all active, validated elective candidates (`Subject.category == "elective"` or linked `elective_group_id`).
2. Flag any ungrouped elective students (`UNGROUPED_ELECTIVE_STUDENT`, `HIGH`) rather than silently mixing them into other cohorts.
3. Order `ElectiveGroup` cohorts deterministically by `(-len(cohort), group_code, group_id)`.
4. Select best-fit rooms honoring `same_room_preferred` (`R-06`) and `allow_multiple_electives_per_room` (`False` default per `V-06`).
5. Under safe default `overflow_policy == "report_conflict"` (`V-05`), overflowing groups are **never silently split** — an `ELECTIVE_OVERFLOW_CONFLICT` (`HIGH`) lists affected students, required capacity, max room capacity, and suggested rooms. Splitting occurs only when `split_across_rooms` is explicitly chosen provisionally (`PROVISIONAL_ELECTIVE_SPLIT`, `MEDIUM`).

---

## 4. Policy Configuration & Classification

Every seating policy is tracked in `allocation_policy_rules`:
- **`CONFIRMED`**: `R-01`..`R-05`
- **`CONFIGURABLE`**: `R-06` (`same_room_preferred`)
- **`INFERRED` / `UNRESOLVED`**: `V-01`..`V-10` (`confirmation_status = "pending_university_review"`)

Confirmed policies cannot be overwritten via provisional settings, and `V-01`..`V-10` cannot be deactivated or falsely promoted to `CONFIRMED`.

---

## 5. Preview and Commit Lifecycle

```
Check Readiness -> Configure Provisional Scope/Options -> Generate Non-Persisting Preview
   -> Inspect Rooms, Electives, Conflicts, Unresolved Rules -> Commit Versioned Allocation
```

`POST /api/v1/allocations/preview` performs all deterministic calculations strictly in memory and writes **zero** `seating_allocations` or `seating_assignments` rows. Committing persists `SeatingAllocation`, `SeatingAssignment`, `AllocationConflict`, and initial `AllocationAuditLog` entries atomically in a single transaction.

---

## 6. Conflict Handling

Conflicts carry severity (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFORMATIONAL`), `conflict_code`, `rule_id`, `message`, `recommended_resolution`, and affected student/room/seat ID lists. Administrators can filter conflicts and record `acknowledged`, `resolved`, or `dismissed` transitions with audit notes.

---

## 7. Manual Override Behavior

After commitment (unless `ARCHIVED`), administrators may:
- Assign an unallocated eligible student to an empty active non-reserved seat (`POST .../assignments`)
- Move an assignment to another free active seat (`PATCH .../assignments/{id}`)
- Remove an assignment (`DELETE .../assignments/{id}`)
- Swap two occupied assignments atomically (`POST .../swap`)

Every manual mutation re-runs `validate_manual_assignment(...)`, requires an audit reason (`>= 3` chars), flips `is_manual_override = True`, updates allocation counters, and writes an `AllocationAuditLog` entry.

---

## 8. Allocation Versioning

`SeatingAllocation` includes `(examination_session_id, allocation_type, version_number)` uniqueness and self-referential `supersedes_allocation_id`. Regenerating via `POST /api/v1/allocations/{id}/regenerate` creates `v(N+1)` while leaving prior versions and their historical assignments/audit trails completely untouched.

---

## 9. API Endpoints

- `GET /api/v1/allocation-policies`, `PATCH /api/v1/allocation-policies/{rule_id}`
- `GET /api/v1/allocations/stats`
- `POST /api/v1/allocations/readiness`
- `POST /api/v1/allocations/preview`
- `POST /api/v1/allocations`, `GET /api/v1/allocations`, `GET /api/v1/allocations/{id}`
- `GET /api/v1/allocations/{id}/rooms`, `GET /api/v1/allocations/{id}/unallocated`
- `GET /api/v1/allocations/{id}/conflicts`, `PATCH /api/v1/allocations/{id}/conflicts/{conflict_id}`
- `POST /api/v1/allocations/{id}/commit`, `PATCH /api/v1/allocations/{id}/status`, `POST /api/v1/allocations/{id}/regenerate`
- `POST /api/v1/allocations/{id}/assignments`, `PATCH /api/v1/allocations/{id}/assignments/{assignment_id}`, `DELETE /api/v1/allocations/{id}/assignments/{assignment_id}`, `POST /api/v1/allocations/{id}/swap`
- `GET /api/v1/allocations/{id}/audit`

---

## 10. Database Structure

Migration `886944e3e2f8_create_seating_allocation_tables.py` adds:
- `allocation_policy_rules`
- `seating_allocations`
- `seating_assignments` (hard `UNIQUE(allocation_id, seat_position_id)` and `UNIQUE(allocation_id, student_id)`)
- `allocation_conflicts`
- `allocation_audit_logs`

---

## 11. Testing Strategy

- **Unit & API tests (`pytest`)**: deterministic repeatability, traversal orders, capacity & inactive exclusions, elective overflow (`report_conflict` vs provisional split), DB unique constraints, atomic swaps, manual moves/removals, audit logging, and versioned regeneration.
- **PostgreSQL 16.16 live integration QA**: end-to-end API + direct DB constraint checks against `examseat-postgres-dev`.
- **Frontend tests (`Vitest`)**: arrangements list, room visualizer & seat inspector, manual controls, and 5-step allocation wizard.

---

## 12. Known Limitations & Remaining University Decisions

- Official university exports (Excel & ReportLab PDFs) depend on institutional template approval (`V-10`) and belong to **Phase 5**.
- `V-01` through `V-10` remain **`UNRESOLVED`**; allocations created under provisional choices require institutional sign-off in [`UNIVERSITY_SEATING_RULE_CONFIRMATION.md`](./UNIVERSITY_SEATING_RULE_CONFIRMATION.md).
