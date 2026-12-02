"""Deterministic regular-subject seating allocation workflow."""

from collections import defaultdict, deque
import uuid

from app.schemas.allocation import ProvisionalPolicyOptions
from app.services.allocation.types import (
    CandidateStudent,
    DetectedConflict,
    PlannedAssignment,
    RoomSeatSlot,
    UnallocatedCandidate,
)


def _candidate_sort_key(c: CandidateStudent) -> tuple[int, int, str, str, str, str]:
    return (
        c.semester if c.semester is not None else 0,
        c.admission_year,
        c.branch_code,
        c.subject_code,
        c.usn,
        str(c.student_id),
    )


def _pick_interleaved(
    queues: dict[tuple[str, str], deque[CandidateStudent]],
    avoid_keys: set[tuple[str, str]],
    avoid_same_branch: bool,
) -> CandidateStudent | None:
    """Pick next candidate deterministically, preferring a different (branch, subject) queue."""
    non_empty_keys = sorted(key for key, q in queues.items() if q)
    if not non_empty_keys:
        return None
    if avoid_same_branch and avoid_keys:
        preferred = [
            key
            for key in non_empty_keys
            if key not in avoid_keys and all(key[0] != ak[0] for ak in avoid_keys)
        ]
        if not preferred:
            preferred = [key for key in non_empty_keys if key not in avoid_keys]
        if preferred:
            # Prefer the largest remaining queue to stay balanced across cohorts
            preferred.sort(key=lambda k: (-len(queues[k]), k))
            return queues[preferred[0]].popleft()

    non_empty_keys.sort(key=lambda k: (-len(queues[k]), k))
    return queues[non_empty_keys[0]].popleft()


def _partition_senior_junior(
    candidates: list[CandidateStudent],
    rule: str,
) -> tuple[list[CandidateStudent], list[CandidateStudent], bool]:
    """Partition candidates into Senior and Junior cohorts if at least two tiers exist."""
    if rule == "by_semester_desc":
        tiers = sorted(
            {(c.semester if c.semester is not None else -c.admission_year) for c in candidates},
            reverse=True,
        )
        if len(tiers) < 2:
            return [], [], False
        senior_tiers = set(tiers[: max(1, len(tiers) // 2)])
        seniors = [
            c
            for c in candidates
            if (c.semester if c.semester is not None else -c.admission_year) in senior_tiers
        ]
        juniors = [
            c
            for c in candidates
            if (c.semester if c.semester is not None else -c.admission_year) not in senior_tiers
        ]
        return seniors, juniors, True

    if rule == "by_admission_year_asc":
        years = sorted({c.admission_year for c in candidates})
        if len(years) < 2:
            return [], [], False
        senior_years = set(years[: max(1, len(years) // 2)])
        seniors = [c for c in candidates if c.admission_year in senior_years]
        juniors = [c for c in candidates if c.admission_year not in senior_years]
        return seniors, juniors, True

    return [], [], False


def _role_for_slot(slot: RoomSeatSlot, policy_options: ProvisionalPolicyOptions) -> str:
    """Return target role ('Senior' or 'Junior') for a seat position under bench pattern + orientation."""
    if slot.bench_type == "three_seater":
        # Confirmed pattern R-01: Senior - Junior - Senior
        if slot.position_index == 2:
            return "Junior"
        return "Senior"
    if slot.bench_type == "two_seater":
        # Confirmed pattern R-02: Junior - Senior (orientation V-04 configurable)
        if policy_options.two_seater_orientation == "left_senior_right_junior":
            return "Senior" if slot.position_index == 1 else "Junior"
        return "Junior" if slot.position_index == 1 else "Senior"
    return "neutral"


def allocate_regular_candidates(
    candidates: list[CandidateStudent],
    available_slots: list[RoomSeatSlot],
    policy_options: ProvisionalPolicyOptions,
    *,
    starting_order: int = 1,
) -> tuple[list[PlannedAssignment], list[UnallocatedCandidate], list[DetectedConflict], set[uuid.UUID]]:
    """
    Deterministically assign regular-subject candidates into physical RoomSeatSlots.

    Guarantees zero duplicate student assignments and zero duplicate seat assignments.
    """
    sorted_candidates = sorted(candidates, key=_candidate_sort_key)
    conflicts: list[DetectedConflict] = []
    assignments: list[PlannedAssignment] = []
    used_seat_ids: set[uuid.UUID] = set()
    assigned_student_ids: set[uuid.UUID] = set()

    if not sorted_candidates:
        return [], [], [], set()

    # Check if Senior/Junior separation is explicitly configured for this provisional run
    seniors, juniors, has_tiers = _partition_senior_junior(
        sorted_candidates, policy_options.senior_junior_rule
    )
    avoid_same_branch = policy_options.same_branch_adjacency_policy == "avoid_same_branch"

    senior_queues: dict[tuple[str, str], deque[CandidateStudent]] = defaultdict(deque)
    junior_queues: dict[tuple[str, str], deque[CandidateStudent]] = defaultdict(deque)
    neutral_queues: dict[tuple[str, str], deque[CandidateStudent]] = defaultdict(deque)

    if has_tiers:
        for c in seniors:
            senior_queues[(c.branch_code, c.subject_code)].append(c)
        for c in juniors:
            junior_queues[(c.branch_code, c.subject_code)].append(c)
    else:
        for c in sorted_candidates:
            neutral_queues[(c.branch_code, c.subject_code)].append(c)

    # Track already used (branch_code, subject_code) per bench to respect V-03 preference
    bench_keys: dict[uuid.UUID, set[tuple[str, str]]] = defaultdict(set)
    bench_branches: dict[uuid.UUID, list[tuple[str, str, uuid.UUID, uuid.UUID]]] = defaultdict(list)

    same_branch_adjacent_students: list[str] = []
    same_branch_adjacent_rooms: set[str] = set()
    same_branch_adjacent_seats: list[str] = []
    fallback_cross_tier_count = 0

    order_counter = starting_order
    for slot in available_slots:
        if slot.seat_position_id in used_seat_ids:
            continue

        chosen: CandidateStudent | None = None
        role_hint = "neutral"
        existing_on_bench = bench_keys[slot.bench_id]

        if has_tiers:
            target_role = _role_for_slot(slot, policy_options)
            primary_queues = senior_queues if target_role == "Senior" else junior_queues
            secondary_queues = junior_queues if target_role == "Senior" else senior_queues

            chosen = _pick_interleaved(primary_queues, existing_on_bench, avoid_same_branch)
            if chosen is not None:
                role_hint = target_role
            else:
                # Primary cohort exhausted (V-08 fallback to remaining students)
                chosen = _pick_interleaved(secondary_queues, existing_on_bench, avoid_same_branch)
                if chosen is not None:
                    role_hint = f"{'Junior' if target_role == 'Senior' else 'Senior'} (V-08 fallback)"
                    fallback_cross_tier_count += 1
        else:
            chosen = _pick_interleaved(neutral_queues, existing_on_bench, avoid_same_branch)

        if chosen is None:
            break

        if chosen.student_id in assigned_student_ids:
            continue

        # Check same-branch/subject adjacency on the same bench (V-03)
        for prev_branch, _prev_subj, prev_student_id, prev_seat_id in bench_branches[slot.bench_id]:
            if prev_branch == chosen.branch_code:
                same_branch_adjacent_students.extend([str(prev_student_id), str(chosen.student_id)])
                same_branch_adjacent_rooms.add(str(slot.room_id))
                same_branch_adjacent_seats.extend([str(prev_seat_id), str(slot.seat_position_id)])

        bench_keys[slot.bench_id].add((chosen.branch_code, chosen.subject_code))
        bench_branches[slot.bench_id].append(
            (chosen.branch_code, chosen.subject_code, chosen.student_id, slot.seat_position_id)
        )
        used_seat_ids.add(slot.seat_position_id)
        assigned_student_ids.add(chosen.student_id)

        assignments.append(
            PlannedAssignment(
                candidate=chosen,
                seat_slot=slot,
                assignment_order=order_counter,
                assignment_status="assigned",
                seat_role_hint=role_hint,
            )
        )
        order_counter += 1

    # Collect unallocated regular students
    unallocated: list[UnallocatedCandidate] = []
    unallocated_student_ids: list[str] = []
    for c in sorted_candidates:
        if c.student_id not in assigned_student_ids:
            unallocated.append(
                UnallocatedCandidate(
                    candidate=c,
                    reason="Insufficient active non-reserved seat capacity in selected rooms.",
                )
            )
            unallocated_student_ids.append(str(c.student_id))

    if unallocated:
        conflicts.append(
            DetectedConflict(
                conflict_code="REGULAR_INSUFFICIENT_CAPACITY",
                severity="CRITICAL",
                message=(
                    f"{len(unallocated)} eligible regular student(s) could not be seated across "
                    f"{len(available_slots)} available active seat(s)."
                ),
                recommended_resolution="Add more active rooms/benches or deselect reserved seat exclusions.",
                affected_student_ids=tuple(sorted(set(unallocated_student_ids))),
            )
        )

    if fallback_cross_tier_count > 0:
        conflicts.append(
            DetectedConflict(
                conflict_code="PROVISIONAL_PARTIAL_COHORT_FALLBACK",
                severity="INFORMATIONAL",
                rule_id="V-08",
                message=(
                    f"{fallback_cross_tier_count} seat(s) were filled using remaining cohort students after one tier finished "
                    "under provisional V-08 'fill_active_seats' policy."
                ),
                recommended_resolution="Confirm university policy V-08 for uneven Senior/Junior counts.",
            )
        )

    if same_branch_adjacent_students:
        unique_students = tuple(sorted(set(same_branch_adjacent_students)))
        conflicts.append(
            DetectedConflict(
                conflict_code="SAME_BRANCH_BENCH_ADJACENCY",
                severity="MEDIUM" if avoid_same_branch else "LOW",
                rule_id="V-03",
                message=(
                    f"{len(unique_students)} student(s) share a physical bench with another student from the same branch "
                    "due to cohort branch distribution or provisional V-03 adjacency rules."
                ),
                recommended_resolution="Include rooms with mixed branch cohorts or review university rule V-03.",
                affected_student_ids=unique_students,
                affected_room_ids=tuple(sorted(same_branch_adjacent_rooms)),
                affected_seat_ids=tuple(sorted(set(same_branch_adjacent_seats))),
            )
        )

    return assignments, unallocated, conflicts, used_seat_ids
