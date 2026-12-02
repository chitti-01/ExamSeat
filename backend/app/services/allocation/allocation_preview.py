"""Room-wise physical bench and seat matrix view builder for preview and persisted allocations."""

from collections import defaultdict
import uuid

from app.models.seating_assignment import SeatingAssignment
from app.schemas.allocation import (
    BenchAllocationViewResponse,
    RoomAllocationViewResponse,
    SeatSlotPreviewResponse,
)
from app.services.allocation.room_selector import LoadedRoomData
from app.services.allocation.types import DetectedConflict, PlannedAssignment


def build_room_views_from_planned(
    rooms: list[LoadedRoomData],
    planned_assignments: list[PlannedAssignment],
    *,
    reserved_seat_ids: set[uuid.UUID],
    conflicts: list[DetectedConflict],
    include_empty_rooms: bool = False,
) -> list[RoomAllocationViewResponse]:
    """Assemble room-wise bench and seat layout previews from in-memory PlannedAssignments."""
    by_seat: dict[uuid.UUID, PlannedAssignment] = {
        pa.seat_slot.seat_position_id: pa for pa in planned_assignments
    }
    rooms_with_assignments = {pa.seat_slot.room_id for pa in planned_assignments}
    conflict_seat_ids: set[str] = set()
    for c in conflicts:
        conflict_seat_ids.update(c.affected_seat_ids)

    views: list[RoomAllocationViewResponse] = []
    for room_data in rooms:
        room = room_data.room
        if not include_empty_rooms and room.id not in rooms_with_assignments:
            continue

        block_code = room.block.code if room.block else ""
        block_name = room.block.name if room.block else ""
        bench_views: list[BenchAllocationViewResponse] = []
        subject_dist: dict[str, int] = defaultdict(int)
        elective_dist: dict[str, int] = defaultdict(int)
        capacity = 0
        occupied = 0
        reserved = 0
        inactive = 0

        for bench in room_data.all_benches:
            seat_views: list[SeatSlotPreviewResponse] = []
            bench_occupied = 0
            bench_active = 0

            ordered_seats = sorted(bench.seat_positions, key=lambda s: (s.position_index, str(s.id)))
            for seat in ordered_seats:
                is_active_effective = bench.is_active and seat.is_active
                is_reserved = is_active_effective and (seat.id in reserved_seat_ids)
                pa = by_seat.get(seat.id)

                if not is_active_effective:
                    inactive += 1
                else:
                    capacity += 1
                    bench_active += 1
                    if is_reserved:
                        reserved += 1

                if pa is not None:
                    occupied += 1
                    bench_occupied += 1
                    c = pa.candidate
                    subject_dist[c.subject_code] += 1
                    if c.elective_group_code:
                        elective_dist[c.elective_group_code] += 1

                    seat_views.append(
                        SeatSlotPreviewResponse(
                            seat_position_id=seat.id,
                            position_index=seat.position_index,
                            position_label=seat.position_label,
                            seat_number=seat.seat_number,
                            seat_is_active=is_active_effective,
                            is_reserved=is_reserved,
                            is_occupied=True,
                            assignment_status=pa.assignment_status,  # type: ignore[arg-type]
                            assignment_order=pa.assignment_order,
                            seat_role_hint=pa.seat_role_hint,
                            is_manual_override=pa.is_manual_override,
                            override_reason=pa.override_reason,
                            has_conflict=str(seat.id) in conflict_seat_ids,
                            student_id=c.student_id,
                            student_usn=c.usn,
                            student_full_name=c.full_name,
                            branch_code=c.branch_code,
                            branch_name=c.branch_name,
                            semester=c.semester,
                            admission_year=c.admission_year,
                            examination_subject_id=c.examination_subject_id,
                            subject_code=c.subject_code,
                            subject_name=c.subject_name,
                            subject_category=c.subject_category,
                            elective_group_id=c.elective_group_id,
                            elective_group_code=c.elective_group_code,
                            elective_group_name=c.elective_group_name,
                        )
                    )
                else:
                    seat_views.append(
                        SeatSlotPreviewResponse(
                            seat_position_id=seat.id,
                            position_index=seat.position_index,
                            position_label=seat.position_label,
                            seat_number=seat.seat_number,
                            seat_is_active=is_active_effective,
                            is_reserved=is_reserved,
                            is_occupied=False,
                            has_conflict=str(seat.id) in conflict_seat_ids,
                        )
                    )

            bench_views.append(
                BenchAllocationViewResponse(
                    bench_id=bench.id,
                    bench_number=bench.bench_number,
                    bench_type=bench.bench_type,
                    seat_count=bench.seat_count,
                    row_number=bench.row_number,
                    column_number=bench.column_number,
                    bench_is_active=bench.is_active,
                    occupied_count=bench_occupied,
                    active_seat_count=bench_active,
                    seat_slots=seat_views,
                )
            )

        views.append(
            RoomAllocationViewResponse(
                room_id=room.id,
                block_id=room.block_id,
                block_code=block_code,
                block_name=block_name,
                room_number=room.room_number,
                room_name=room.room_name,
                floor_number=room.floor_number,
                room_type=room.room_type,
                capacity=capacity,
                occupied_seats=occupied,
                empty_seats=max(0, capacity - occupied - reserved),
                reserved_seats=reserved,
                inactive_seats=inactive,
                subject_distribution=dict(sorted(subject_dist.items())),
                elective_group_distribution=dict(sorted(elective_dist.items())),
                benches=bench_views,
            )
        )

    return views


def build_room_views_from_assignments(
    rooms: list[LoadedRoomData],
    assignments: list[SeatingAssignment],
    *,
    reserved_seat_ids: set[uuid.UUID],
    conflict_seat_ids: set[str],
    include_empty_rooms: bool = True,
) -> list[RoomAllocationViewResponse]:
    """Assemble room-wise physical seat layout from persisted SeatingAssignment ORM records."""
    by_seat: dict[uuid.UUID, SeatingAssignment] = {a.seat_position_id: a for a in assignments}
    rooms_with_assignments = {a.room_id for a in assignments}

    views: list[RoomAllocationViewResponse] = []
    for room_data in rooms:
        room = room_data.room
        if not include_empty_rooms and room.id not in rooms_with_assignments:
            continue

        block_code = room.block.code if room.block else ""
        block_name = room.block.name if room.block else ""
        bench_views: list[BenchAllocationViewResponse] = []
        subject_dist: dict[str, int] = defaultdict(int)
        elective_dist: dict[str, int] = defaultdict(int)
        capacity = 0
        occupied = 0
        reserved = 0
        inactive = 0

        for bench in room_data.all_benches:
            seat_views: list[SeatSlotPreviewResponse] = []
            bench_occupied = 0
            bench_active = 0

            ordered_seats = sorted(bench.seat_positions, key=lambda s: (s.position_index, str(s.id)))
            for seat in ordered_seats:
                is_active_effective = bench.is_active and seat.is_active
                is_reserved = is_active_effective and (seat.id in reserved_seat_ids)
                assignment = by_seat.get(seat.id)

                if not is_active_effective:
                    inactive += 1
                else:
                    capacity += 1
                    bench_active += 1
                    if is_reserved:
                        reserved += 1

                if assignment is not None:
                    occupied += 1
                    bench_occupied += 1
                    student = assignment.student
                    exam_subj = assignment.examination_subject
                    subj = exam_subj.subject if exam_subj else None
                    eg = assignment.elective_group
                    subj_code = subj.code if subj else "UNKNOWN"
                    subject_dist[subj_code] += 1
                    if eg:
                        elective_dist[eg.group_code] += 1

                    seat_views.append(
                        SeatSlotPreviewResponse(
                            seat_position_id=seat.id,
                            position_index=seat.position_index,
                            position_label=seat.position_label,
                            seat_number=seat.seat_number,
                            seat_is_active=is_active_effective,
                            is_reserved=is_reserved,
                            is_occupied=True,
                            assignment_id=assignment.id,
                            assignment_status=assignment.assignment_status,  # type: ignore[arg-type]
                            assignment_order=assignment.assignment_order,
                            seat_role_hint=assignment.seat_role_hint,
                            is_manual_override=assignment.is_manual_override,
                            override_reason=assignment.override_reason,
                            has_conflict=str(seat.id) in conflict_seat_ids,
                            student_id=student.id if student else assignment.student_id,
                            student_usn=student.usn if student else None,
                            student_full_name=student.full_name if student else None,
                            branch_code=student.branch.code if student and student.branch else None,
                            branch_name=student.branch.name if student and student.branch else None,
                            semester=student.semester if student else None,
                            admission_year=student.admission_year if student else None,
                            examination_subject_id=assignment.examination_subject_id,
                            subject_code=subj.code if subj else None,
                            subject_name=subj.name if subj else None,
                            subject_category=subj.category if subj else None,
                            elective_group_id=assignment.elective_group_id,
                            elective_group_code=eg.group_code if eg else None,
                            elective_group_name=eg.group_name if eg else None,
                        )
                    )
                else:
                    seat_views.append(
                        SeatSlotPreviewResponse(
                            seat_position_id=seat.id,
                            position_index=seat.position_index,
                            position_label=seat.position_label,
                            seat_number=seat.seat_number,
                            seat_is_active=is_active_effective,
                            is_reserved=is_reserved,
                            is_occupied=False,
                            has_conflict=str(seat.id) in conflict_seat_ids,
                        )
                    )

            bench_views.append(
                BenchAllocationViewResponse(
                    bench_id=bench.id,
                    bench_number=bench.bench_number,
                    bench_type=bench.bench_type,
                    seat_count=bench.seat_count,
                    row_number=bench.row_number,
                    column_number=bench.column_number,
                    bench_is_active=bench.is_active,
                    occupied_count=bench_occupied,
                    active_seat_count=bench_active,
                    seat_slots=seat_views,
                )
            )

        views.append(
            RoomAllocationViewResponse(
                room_id=room.id,
                block_id=room.block_id,
                block_code=block_code,
                block_name=block_name,
                room_number=room.room_number,
                room_name=room.room_name,
                floor_number=room.floor_number,
                room_type=room.room_type,
                capacity=capacity,
                occupied_seats=occupied,
                empty_seats=max(0, capacity - occupied - reserved),
                reserved_seats=reserved,
                inactive_seats=inactive,
                subject_distribution=dict(sorted(subject_dist.items())),
                elective_group_distribution=dict(sorted(elective_dist.items())),
                benches=bench_views,
            )
        )

    return views
