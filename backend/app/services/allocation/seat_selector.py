"""Deterministic physical seat selection respecting active status, traversal order, and reservations."""

import uuid

from app.schemas.allocation import PartialBenchPolicyOption, TraversalOrderOption
from app.services.allocation.room_selector import LoadedRoomData
from app.services.allocation.types import DetectedConflict, RoomSeatSlot


def select_room_seats(
    room_data: LoadedRoomData,
    *,
    traversal_order: TraversalOrderOption = "row_major",
    reserved_seat_ids: set[uuid.UUID] | None = None,
    partial_bench_policy: PartialBenchPolicyOption = "fill_active_seats",
) -> tuple[list[RoomSeatSlot], list[DetectedConflict], int]:
    """
    Build deterministically ordered active RoomSeatSlot entries for one room.

    Returns `(slots, conflicts, reserved_count_in_room)`.
    """
    reserved_set = reserved_seat_ids or set()
    room = room_data.room
    block_code = room.block.code if room.block else ""
    block_name = room.block.name if room.block else ""

    ordered_benches = list(room_data.active_benches)
    if traversal_order == "column_major":
        ordered_benches.sort(
            key=lambda b: (b.column_number, b.row_number, b.bench_number, str(b.id))
        )
    elif traversal_order == "serpentine":
        ordered_benches.sort(
            key=lambda b: (
                b.row_number,
                -b.column_number if (b.row_number % 2 == 0) else b.column_number,
                b.bench_number,
                str(b.id),
            )
        )
    else:
        ordered_benches.sort(
            key=lambda b: (b.row_number, b.column_number, b.bench_number, str(b.id))
        )

    slots: list[RoomSeatSlot] = []
    conflicts: list[DetectedConflict] = []
    reserved_count = 0
    skipped_partial_benches: list[str] = []

    for bench in ordered_benches:
        ordered_seats = sorted(bench.seat_positions, key=lambda s: (s.position_index, str(s.id)))
        active_seats = [s for s in ordered_seats if s.is_active]

        if partial_bench_policy == "skip_partial_benches" and len(active_seats) < len(ordered_seats):
            skipped_partial_benches.append(bench.bench_number)
            continue

        bench_usable_seats = [s for s in active_seats if s.id not in reserved_set]
        reserved_here = len(active_seats) - len(bench_usable_seats)
        reserved_count += reserved_here

        for seat in bench_usable_seats:
            slots.append(
                RoomSeatSlot(
                    room_id=room.id,
                    block_id=room.block_id,
                    block_code=block_code,
                    block_name=block_name,
                    room_number=room.room_number,
                    room_name=room.room_name,
                    floor_number=room.floor_number,
                    room_type=room.room_type,
                    bench_id=bench.id,
                    bench_number=bench.bench_number,
                    bench_type=bench.bench_type,
                    row_number=bench.row_number,
                    column_number=bench.column_number,
                    seat_position_id=seat.id,
                    position_index=seat.position_index,
                    position_label=seat.position_label,
                    seat_number=seat.seat_number,
                    bench_active_seat_count=len(bench_usable_seats),
                )
            )

    if skipped_partial_benches:
        conflicts.append(
            DetectedConflict(
                conflict_code="PARTIAL_BENCHES_SKIPPED",
                severity="INFORMATIONAL",
                rule_id="V-08",
                message=(
                    f"Room {room.room_number}: skipped {len(skipped_partial_benches)} partially active bench(es) "
                    f"({', '.join(skipped_partial_benches)}) under provisional V-08 policy 'skip_partial_benches'."
                ),
                recommended_resolution="Confirm university policy V-08 for partially disabled benches.",
                affected_room_ids=(str(room.id),),
            )
        )

    return slots, conflicts, reserved_count
