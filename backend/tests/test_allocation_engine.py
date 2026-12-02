"""Unit tests for deterministic regular allocation, seat selection, capacity, and policy governance."""

from datetime import date, time
import uuid

from sqlalchemy.orm import Session

from app.models.bench import Bench
from app.models.block import Block
from app.models.branch import Branch
from app.models.examination import Examination
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.models.room import Room
from app.models.seat_position import SeatPosition
from app.models.student import Student
from app.models.student_eligibility import StudentEligibility
from app.models.subject import Subject
from app.schemas.allocation import AllocationPreviewRequest, ProvisionalPolicyOptions
from app.services.allocation.allocation_orchestrator import AllocationOrchestrator
from app.services.allocation.policy_resolver import PROVISIONAL_DISCLAIMER
from app.services.allocation.room_selector import load_candidate_rooms
from app.services.allocation.seat_selector import select_room_seats


def _seed_regular_fixture(db_session: Session) -> dict[str, object]:
    b_cse = Branch(code="208", name="Computer Science", display_name="CSE")
    b_ece = Branch(code="401", name="Electronics", display_name="ECE")
    db_session.add_all([b_cse, b_ece])
    db_session.flush()

    block = Block(code="BLK-A", name="Academic Block A", is_active=True)
    db_session.add(block)
    db_session.flush()

    room_active = Room(
        block_id=block.id,
        room_number="101",
        room_name="Hall 101",
        floor_number=1,
        room_type="classroom",
        is_active=True,
    )
    room_inactive = Room(
        block_id=block.id,
        room_number="102",
        room_name="Hall 102",
        floor_number=1,
        room_type="classroom",
        is_active=False,
    )
    db_session.add_all([room_active, room_inactive])
    db_session.flush()

    # Active room: Bench B1 (3-seater, all active), Bench B2 (2-seater, 1 seat disabled), Bench B3 (inactive bench)
    bench1 = Bench(
        room_id=room_active.id,
        bench_number="B1",
        bench_type="three_seater",
        seat_count=3,
        row_number=1,
        column_number=1,
        is_active=True,
    )
    bench2 = Bench(
        room_id=room_active.id,
        bench_number="B2",
        bench_type="two_seater",
        seat_count=2,
        row_number=1,
        column_number=2,
        is_active=True,
    )
    bench3_inactive = Bench(
        room_id=room_active.id,
        bench_number="B3",
        bench_type="two_seater",
        seat_count=2,
        row_number=2,
        column_number=1,
        is_active=False,
    )
    db_session.add_all([bench1, bench2, bench3_inactive])
    db_session.flush()

    seats = [
        SeatPosition(bench_id=bench1.id, position_index=1, position_label="LEFT", seat_number="B1-S1", is_active=True),
        SeatPosition(bench_id=bench1.id, position_index=2, position_label="MIDDLE", seat_number="B1-S2", is_active=True),
        SeatPosition(bench_id=bench1.id, position_index=3, position_label="RIGHT", seat_number="B1-S3", is_active=True),
        SeatPosition(bench_id=bench2.id, position_index=1, position_label="LEFT", seat_number="B2-S1", is_active=True),
        SeatPosition(bench_id=bench2.id, position_index=2, position_label="RIGHT", seat_number="B2-S2", is_active=False),
        SeatPosition(bench_id=bench3_inactive.id, position_index=1, position_label="LEFT", seat_number="B3-S1", is_active=True),
        SeatPosition(bench_id=bench3_inactive.id, position_index=2, position_label="RIGHT", seat_number="B3-S2", is_active=True),
    ]
    db_session.add_all(seats)

    # Inactive room seats must never be used
    bench_inact_rm = Bench(
        room_id=room_inactive.id,
        bench_number="X1",
        bench_type="two_seater",
        seat_count=2,
        row_number=1,
        column_number=1,
        is_active=True,
    )
    db_session.add(bench_inact_rm)
    db_session.flush()
    db_session.add(
        SeatPosition(bench_id=bench_inact_rm.id, position_index=1, position_label="LEFT", seat_number="X1-S1", is_active=True)
    )

    exam = Examination(
        code="SEE-DEC26",
        name="Semester End Examination Dec 2026",
        exam_type="see",
        academic_year="2026-2027",
        start_date=date(2026, 12, 10),
        end_date=date(2026, 12, 20),
        status="scheduled",
        is_active=True,
    )
    db_session.add(exam)
    db_session.flush()

    sess = ExaminationSession(
        examination_id=exam.id,
        exam_date=date(2026, 12, 11),
        session_name="Forenoon",
        session_type="FN",
        start_time=time(9, 30),
        end_time=time(12, 30),
        status="scheduled",
        is_active=True,
    )
    db_session.add(sess)
    db_session.flush()

    subj_cse = Subject(code="CS501", name="Algorithms", branch_id=b_cse.id, semester=5, category="regular", is_active=True)
    subj_ece = Subject(code="EC301", name="Signals", branch_id=b_ece.id, semester=3, category="regular", is_active=True)
    db_session.add_all([subj_cse, subj_ece])
    db_session.flush()

    map_cse = ExaminationSubject(examination_id=exam.id, subject_id=subj_cse.id, session_id=sess.id, is_active=True)
    map_ece = ExaminationSubject(examination_id=exam.id, subject_id=subj_ece.id, session_id=sess.id, is_active=True)
    db_session.add_all([map_cse, map_ece])
    db_session.flush()

    s1 = Student(usn="2082400001", first_name="A", last_name="One", full_name="A One", branch_id=b_cse.id, admission_year=2024, semester=5, is_active=True)
    s2 = Student(usn="2082400002", first_name="B", last_name="Two", full_name="B Two", branch_id=b_cse.id, admission_year=2024, semester=5, is_active=True)
    s3 = Student(usn="4012500001", first_name="C", last_name="Three", full_name="C Three", branch_id=b_ece.id, admission_year=2025, semester=3, is_active=True)
    s4 = Student(usn="4012500002", first_name="D", last_name="Four", full_name="D Four", branch_id=b_ece.id, admission_year=2025, semester=3, is_active=True)
    s5_ineligible = Student(usn="4012500003", first_name="E", last_name="Five", full_name="E Five", branch_id=b_ece.id, admission_year=2025, semester=3, is_active=True)
    s6_inactive = Student(usn="2082400099", first_name="F", last_name="Six", full_name="F Six", branch_id=b_cse.id, admission_year=2024, semester=5, is_active=False)
    db_session.add_all([s1, s2, s3, s4, s5_ineligible, s6_inactive])
    db_session.flush()

    db_session.add_all([
        StudentEligibility(student_id=s1.id, examination_id=exam.id, subject_id=subj_cse.id, examination_subject_id=map_cse.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
        StudentEligibility(student_id=s2.id, examination_id=exam.id, subject_id=subj_cse.id, examination_subject_id=map_cse.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
        StudentEligibility(student_id=s3.id, examination_id=exam.id, subject_id=subj_ece.id, examination_subject_id=map_ece.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
        StudentEligibility(student_id=s4.id, examination_id=exam.id, subject_id=subj_ece.id, examination_subject_id=map_ece.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
        # Debarred / ineligible must never be seated
        StudentEligibility(student_id=s5_ineligible.id, examination_id=exam.id, subject_id=subj_ece.id, examination_subject_id=map_ece.id, session_id=sess.id, eligibility_status="debarred", validation_status="validated", is_active=True),
        # Inactive master student must never be seated
        StudentEligibility(student_id=s6_inactive.id, examination_id=exam.id, subject_id=subj_cse.id, examination_subject_id=map_cse.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
    ])
    db_session.commit()

    return {
        "session_id": sess.id,
        "room_active_id": room_active.id,
        "room_inactive_id": room_inactive.id,
        "disabled_seat_id": seats[4].id,
        "inactive_bench_seat_ids": {seats[5].id, seats[6].id},
        "ineligible_student_id": s5_ineligible.id,
        "inactive_student_id": s6_inactive.id,
    }


def test_regular_allocation_deterministic_capacity_and_exclusions(db_session: Session) -> None:
    fx = _seed_regular_fixture(db_session)
    orch = AllocationOrchestrator()

    req = AllocationPreviewRequest(
        examination_session_id=fx["session_id"],  # type: ignore[arg-type]
        allocation_type="regular",
        policy_options=ProvisionalPolicyOptions(
            senior_junior_rule="by_semester_desc",
            same_branch_adjacency_policy="avoid_same_branch",
            traversal_order="row_major",
        ),
    )

    preview_a = orch.generate_preview(db_session, req)
    preview_b = orch.generate_preview(db_session, req)

    # 4 valid candidates, exactly 4 active seats (B1 has 3, B2 has 1 active + 1 disabled, B3 inactive, X1 inactive room)
    assert preview_a.total_eligible_students == 4
    assert preview_a.allocated_students == 4
    assert preview_a.unallocated_students == 0
    assert preview_a.total_available_seats == 4
    assert preview_a.total_rooms_used == 1
    assert preview_a.is_provisional is True
    assert preview_a.provisional_label == PROVISIONAL_DISCLAIMER

    # Exact repeatability for identical inputs & policies
    slots_a = [
        (s.seat_position_id, s.student_id, s.seat_role_hint)
        for r in preview_a.rooms
        for b in r.benches
        for s in b.seat_slots
    ]
    slots_b = [
        (s.seat_position_id, s.student_id, s.seat_role_hint)
        for r in preview_b.rooms
        for b in r.benches
        for s in b.seat_slots
    ]
    assert slots_a == slots_b

    # Verify excluded inactive bench/seat/room and ineligible/inactive students are never assigned
    assigned_student_ids = {
        s.student_id for r in preview_a.rooms for b in r.benches for s in b.seat_slots if s.is_occupied
    }
    assert fx["ineligible_student_id"] not in assigned_student_ids
    assert fx["inactive_student_id"] not in assigned_student_ids
    assert len(assigned_student_ids) == 4  # zero duplicates

    seat_slot_map = {
        s.seat_number: s for r in preview_a.rooms for b in r.benches for s in b.seat_slots
    }
    assert seat_slot_map["B2-S2"].seat_is_active is False
    assert seat_slot_map["B2-S2"].is_occupied is False
    assert seat_slot_map["B3-S1"].seat_is_active is False
    assert seat_slot_map["B3-S1"].is_occupied is False

    # Confirm 3-seater pattern role hints: Senior (Sem 5) - Junior (Sem 3) - Senior (Sem 5)
    assert seat_slot_map["B1-S1"].seat_role_hint == "Senior"
    assert seat_slot_map["B1-S2"].seat_role_hint == "Junior"
    assert seat_slot_map["B1-S3"].seat_role_hint == "Senior"
    assert seat_slot_map["B1-S1"].branch_code == "208"
    assert seat_slot_map["B1-S2"].branch_code == "401"
    assert seat_slot_map["B1-S3"].branch_code == "208"


def test_seat_traversal_modes_and_reserved_exclusion(db_session: Session) -> None:
    fx = _seed_regular_fixture(db_session)
    rooms, _ = load_candidate_rooms(db_session)
    assert len(rooms) == 1
    room_data = rooms[0]

    row_major_slots, _, _ = select_room_seats(room_data, traversal_order="row_major")
    col_major_slots, _, _ = select_room_seats(room_data, traversal_order="column_major")
    assert [s.seat_number for s in row_major_slots] == ["B1-S1", "B1-S2", "B1-S3", "B2-S1"]
    assert [s.seat_number for s in col_major_slots] == ["B1-S1", "B1-S2", "B1-S3", "B2-S1"]

    reserved_id = row_major_slots[0].seat_position_id
    after_reserved, _, res_cnt = select_room_seats(
        room_data,
        traversal_order="row_major",
        reserved_seat_ids={reserved_id},
    )
    assert res_cnt == 1
    assert len(after_reserved) == 3
    assert all(s.seat_position_id != reserved_id for s in after_reserved)

    # Skipping partially disabled bench B2 leaves only B1 (3 seats) and emits V-08 advisory
    skip_partial, partial_conflicts, _ = select_room_seats(
        room_data,
        partial_bench_policy="skip_partial_benches",
    )
    assert [s.seat_number for s in skip_partial] == ["B1-S1", "B1-S2", "B1-S3"]
    assert any(c.rule_id == "V-08" for c in partial_conflicts)
