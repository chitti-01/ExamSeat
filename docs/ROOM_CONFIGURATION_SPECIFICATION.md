# ExamSeat — Room, Bench & Physical Seating Configuration Specification

## 1. Overview

Phase 3A establishes ExamSeat's physical examination infrastructure independently of examination scheduling or seating allocation algorithms. Every building block, room, bench, and individual seat position is modeled as reusable master data.

---

## 2. Physical Data Model

### 2.1 Block (`blocks`)
Represents a campus building or academic wing:
- `id` (UUID PK), `code` (unique, normalized uppercase), `name`, `description` (optional), `location` (optional), `is_active`, timestamps.
- **Safe Deletion Rule**: Deleting a block via `DELETE /api/v1/blocks/{block_id}` is blocked with HTTP `409 Conflict` whenever one or more rooms belong to that block.

### 2.2 Room (`rooms`)
Represents an examination hall inside a Block:
- `id` (UUID PK), `block_id` (FK -> `blocks.id`, `ON DELETE RESTRICT`), `room_number` (unique within `block_id`), `room_name` (optional), `floor_number` (`-5..100`), `room_type` (`classroom`, `lecture_hall`, `examination_hall`, `drawing_hall`, `seminar_hall`), `is_active`, `notes`, `deactivated_at`, timestamps.
- **Safe Deactivation Rule**: `DELETE /api/v1/rooms/{room_id}` performs soft deactivation (`is_active = false`, `deactivated_at = now()`) to preserve layout and future examination history.

### 2.3 Bench (`benches`)
Represents an individual physical bench placed on a room's 2D `(row_number, column_number)` layout grid:
- `id` (UUID PK), `room_id` (FK -> `rooms.id`, `ON DELETE CASCADE`), `bench_number` (unique within room), `bench_type` (extensible string; currently `"three_seater"` and `"two_seater"`), `seat_count`, `row_number`, `column_number`, `is_active`, `notes`, timestamps.
- Mixed bench types within the same room are natively supported (e.g., 20 three-seater benches + 10 two-seater benches).
- Uniqueness enforced on both `(room_id, bench_number)` and `(room_id, row_number, column_number)`.

### 2.4 SeatPosition (`seat_positions`)
Represents an individual physical seat on a bench:
- `id` (UUID PK), `bench_id` (FK -> `benches.id`, `ON DELETE CASCADE`), `position_index` (`1..N`, unique within bench), `position_label` (`LEFT`, `MIDDLE`, `RIGHT`), `seat_number`, `is_active`, timestamps.
- **Extensibility**: New bench types (e.g., 4-seater or single-desk) only require adding an entry to `BENCH_TYPE_SPECS` in `backend/app/services/room_capacity_service.py` — no database schema redesign required.

---

## 3. Authoritative Backend Capacity Calculation

Room capacities are **never stored as manual overrides** and **never trusted from frontend requests**. `calculate_room_capacity()` computes:

- `total_benches`: count of all benches in the room
- `active_benches` / `inactive_benches`
- `three_seater_benches` / `active_three_seater_benches`
- `two_seater_benches` / `active_two_seater_benches`
- `total_physical_seats`: sum of physical seat positions across all benches
- `available_seats`: count of seats where **`bench.is_active == True` AND `seat.is_active == True`**
- `disabled_seats`: `total_physical_seats - available_seats`
- `calculated_capacity`: `available_seats`

### Example Verification
- `20` active three-seater benches (`60` seats) + `10` active two-seater benches (`20` seats) = **`80` seats**.
- Disabling 1 individual seat reduces `available_seats` and `calculated_capacity` to **`79`** (`disabled_seats = 1`).
- Deactivating a two-seater bench subtracts its `2` seats from `calculated_capacity`.

---

## 4. Visual Layout Configuration & APIs

- `GET /api/v1/rooms/{room_id}/layout`: Returns room metadata, ordered benches with nested seat positions, grid bounds (`max_row`, `max_column`), and backend capacity breakdown.
- `PUT /api/v1/rooms/{room_id}/layout`: Atomically validates and persists the room's bench & seat layout, rejecting duplicate bench numbers, overlapping `(row_number, column_number)` cells, unsupported bench types, or mismatched seat counts.
- `GET /api/v1/rooms/{room_id}/capacity`: Returns live backend capacity breakdown.
- `POST /api/v1/rooms/{room_id}/benches`, `PUT /api/v1/benches/{bench_id}`, `DELETE /api/v1/benches/{bench_id}`: Individual bench operations returning updated capacity.

---

## 5. Future Allocation Integration (Phases 3B & 4)

- Physical `SeatPosition` rows intentionally omit `SENIOR` / `JUNIOR` tags.
- During Phase 3B regular allocation, an allocation policy engine will map:
  - `three_seater` positions `(1, 2, 3)` -> `Senior – Junior – Senior`
  - `two_seater` positions `(1, 2)` -> `Junior – Senior`
  subject to university confirmation of items `V-02` through `V-09` in [ALLOCATION_RULES.md](ALLOCATION_RULES.md).

---

## 6. Assumptions Requiring University Verification

1. **Grid Coordinate Orientation**: Whether Row 1 begins directly at the invigilator desk and Column 1 is left-to-right from the invigilator's viewpoint (`V-04`, `V-07`).
2. **Seat Labeling Convention**: Default seat labels (`{bench_number}-S1`, etc.) are customizable per seat in the Layout Editor; official university hall seat-numbering prefixes should be verified before Phase 5 PDF notice generation (`V-07`, `V-10`).
3. **Partial / Disabled Bench Policy**: Confirm whether benches with one broken/disabled seat remain eligible for remaining active seats during regular paired exams (`V-08`).
