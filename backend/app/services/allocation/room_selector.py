"""Deterministic physical room loader and ordering helper."""

from dataclasses import dataclass
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.bench import Bench
from app.models.room import Room
from app.services.allocation.types import DetectedConflict


@dataclass
class LoadedRoomData:
    """Room ORM along with pre-loaded benches/seats and active capacity summary."""

    room: Room
    active_benches: list[Bench]
    all_benches: list[Bench]
    active_seat_count: int
    total_seat_count: int
    has_three_seater: bool
    has_two_seater: bool
    has_partial_benches: bool


def load_candidate_rooms(
    db: Session,
    *,
    room_ids: list[uuid.UUID] | None = None,
    block_ids: list[uuid.UUID] | None = None,
) -> tuple[list[LoadedRoomData], list[DetectedConflict]]:
    """Load deterministically ordered active rooms along with conflicts for inactive selections."""
    stmt = (
        select(Room)
        .options(
            selectinload(Room.block),
            selectinload(Room.benches).selectinload(Bench.seat_positions),
        )
    )
    if room_ids is not None:
        if not room_ids:
            return [], [
                DetectedConflict(
                    conflict_code="NO_ROOMS_SELECTED",
                    severity="CRITICAL",
                    message="No rooms were specified for seating allocation.",
                    recommended_resolution="Select at least one active examination room.",
                )
            ]
        stmt = stmt.where(Room.id.in_(room_ids))
    if block_ids is not None:
        if not block_ids:
            return [], [
                DetectedConflict(
                    conflict_code="NO_BLOCKS_SELECTED",
                    severity="CRITICAL",
                    message="No blocks were specified for seating allocation.",
                    recommended_resolution="Select at least one active academic block.",
                )
            ]
        stmt = stmt.where(Room.block_id.in_(block_ids))

    raw_rooms = list(db.execute(stmt).scalars().all())
    conflicts: list[DetectedConflict] = []

    if room_ids is not None:
        found_ids = {r.id for r in raw_rooms}
        missing = [str(rid) for rid in room_ids if rid not in found_ids]
        if missing:
            conflicts.append(
                DetectedConflict(
                    conflict_code="REQUESTED_ROOM_NOT_FOUND",
                    severity="HIGH",
                    message=f"{len(missing)} requested room ID(s) do not exist.",
                    recommended_resolution="Refresh available rooms and re-select valid active rooms.",
                    affected_room_ids=tuple(sorted(missing)),
                )
            )

    active_loaded: list[LoadedRoomData] = []
    for room in raw_rooms:
        block = room.block
        if not room.is_active or (block is not None and not block.is_active):
            if room_ids is not None or block_ids is not None:
                conflicts.append(
                    DetectedConflict(
                        conflict_code="INACTIVE_ROOM_EXCLUDED",
                        severity="MEDIUM",
                        message=f"Room {room.room_number} (Block {block.code if block else '?'}) is inactive and excluded.",
                        recommended_resolution="Activate the room/block in Blocks & Rooms or remove it from selection.",
                        affected_room_ids=(str(room.id),),
                    )
                )
            continue

        all_benches = sorted(
            list(room.benches),
            key=lambda b: (b.row_number, b.column_number, b.bench_number, str(b.id)),
        )
        active_benches = [b for b in all_benches if b.is_active]

        active_seats = 0
        total_seats = 0
        has_three = False
        has_two = False
        has_partial = False

        for bench in all_benches:
            seats = list(bench.seat_positions)
            total_seats += len(seats)
            if bench.is_active:
                active_on_bench = sum(1 for s in seats if s.is_active)
                active_seats += active_on_bench
                if bench.bench_type == "three_seater":
                    has_three = True
                elif bench.bench_type == "two_seater":
                    has_two = True
                if 0 < active_on_bench < len(seats):
                    has_partial = True

        active_loaded.append(
            LoadedRoomData(
                room=room,
                active_benches=active_benches,
                all_benches=all_benches,
                active_seat_count=active_seats,
                total_seat_count=total_seats,
                has_three_seater=has_three,
                has_two_seater=has_two,
                has_partial_benches=has_partial,
            )
        )

    active_loaded.sort(
        key=lambda item: (
            item.room.block.code if item.room.block else "",
            item.room.floor_number,
            item.room.room_number,
            str(item.room.id),
        )
    )
    return active_loaded, conflicts
