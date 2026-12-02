"""API, manual seat adjustments, atomic swap, DB unique constraints, audit log, and versioned regeneration tests."""

from datetime import date, time
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.bench import Bench
from app.models.block import Block
from app.models.branch import Branch
from app.models.examination import Examination
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.models.room import Room
from app.models.seat_position import SeatPosition
from app.models.seating_allocation import SeatingAllocation
from app.models.student import Student
from app.models.student_eligibility import StudentEligibility
from app.models.subject import Subject


def _seed_api_fixture(db_session: Session) -> dict[str, object]:
    branch = Branch(code="208", name="Computer Science", display_name="CSE")
    db_session.add(branch)
    db_session.flush()

    block = Block(code="BLK-M", name="Main Block", is_active=True)
    db_session.add(block)
    db_session.flush()

    room = Room(block_id=block.id, room_number="301", floor_number=3, room_type="classroom", is_active=True)
    db_session.add(room)
    db_session.flush()

    bench = Bench(room_id=room.id, bench_number="B1", bench_type="three_seater", seat_count=3, row_number=1, column_number=1, is_active=True)
    db_session.add(bench)
    db_session.flush()

    s1_pos = SeatPosition(bench_id=bench.id, position_index=1, position_label="LEFT", seat_number="B1-S1", is_active=True)
    s2_pos = SeatPosition(bench_id=bench.id, position_index=2, position_label="MIDDLE", seat_number="B1-S2", is_active=True)
    s3_pos = SeatPosition(bench_id=bench.id, position_index=3, position_label="RIGHT", seat_number="B1-S3", is_active=True)
    db_session.add_all([s1_pos, s2_pos, s3_pos])

    exam = Examination(
        code="REG-API-26",
        name="Midterm API Test",
        exam_type="ia",
        academic_year="2026-2027",
        start_date=date(2026, 12, 10),
        end_date=date(2026, 12, 15),
        status="scheduled",
        is_active=True,
    )
    db_session.add(exam)
    db_session.flush()

    sess = ExaminationSession(
        examination_id=exam.id,
        exam_date=date(2026, 12, 11),
        session_name="Morning Slot",
        session_type="FN",
        start_time=time(9, 0),
        end_time=time(11, 0),
        status="scheduled",
        is_active=True,
    )
    db_session.add(sess)
    db_session.flush()

    subj = Subject(code="CS101", name="Programming", branch_id=branch.id, semester=1, category="regular", is_active=True)
    db_session.add(subj)
    db_session.flush()

    mapping = ExaminationSubject(examination_id=exam.id, subject_id=subj.id, session_id=sess.id, is_active=True)
    db_session.add(mapping)
    db_session.flush()

    st1 = Student(usn="2082600001", first_name="Student", last_name="One", full_name="Student One", branch_id=branch.id, admission_year=2026, semester=1, is_active=True)
    st2 = Student(usn="2082600002", first_name="Student", last_name="Two", full_name="Student Two", branch_id=branch.id, admission_year=2026, semester=1, is_active=True)
    db_session.add_all([st1, st2])
    db_session.flush()

    db_session.add_all([
        StudentEligibility(student_id=st1.id, examination_id=exam.id, subject_id=subj.id, examination_subject_id=mapping.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
        StudentEligibility(student_id=st2.id, examination_id=exam.id, subject_id=subj.id, examination_subject_id=mapping.id, session_id=sess.id, eligibility_status="eligible", validation_status="validated", is_active=True),
    ])
    db_session.commit()
    return {
        "session_id": str(sess.id),
        "mapping_id": str(mapping.id),
        "st1_id": str(st1.id),
        "st2_id": str(st2.id),
        "s1_pos_id": str(s1_pos.id),
        "s2_pos_id": str(s2_pos.id),
        "s3_pos_id": str(s3_pos.id),
    }


def test_preview_does_not_persist_and_policy_governance_is_protected(
    api_client: TestClient,
    db_session: Session,
) -> None:
    fx = _seed_api_fixture(db_session)

    # Preview returns 2 assigned seats + 1 empty seat without saving any SeatingAllocation rows
    prev_resp = api_client.post(
        "/api/v1/allocations/preview",
        json={"examination_session_id": fx["session_id"], "allocation_type": "regular", "policy_options": {}},
    )
    assert prev_resp.status_code == 200
    prev_data = prev_resp.json()
    assert prev_data["allocated_students"] == 2
    assert prev_data["is_provisional"] is True
    assert db_session.execute(select(SeatingAllocation)).scalars().all() == []

    # Policies list contains V-01..V-10 unresolved, and confirmed rule R-01 refuses edit
    pol_resp = api_client.get("/api/v1/allocation-policies")
    assert pol_resp.status_code == 200
    rules = {r["rule_id"]: r for r in pol_resp.json()}
    assert rules["V-05"]["classification"] == "UNRESOLVED"
    assert rules["R-01"]["classification"] == "CONFIRMED"

    r01_patch = api_client.patch("/api/v1/allocation-policies/R-01", json={"configured_value": {"hack": True}})
    assert r01_patch.status_code == 400


def test_commit_manual_move_swap_remove_duplicate_guards_and_regeneration(
    api_client: TestClient,
    db_session: Session,
) -> None:
    fx = _seed_api_fixture(db_session)

    # Commit v1 allocation
    create_resp = api_client.post(
        "/api/v1/allocations",
        json={
            "examination_session_id": fx["session_id"],
            "allocation_type": "regular",
            "commit_immediately": True,
            "policy_options": {"traversal_order": "row_major"},
        },
    )
    assert create_resp.status_code == 201
    v1 = create_resp.json()
    v1_id = v1["id"]
    assert v1["version_number"] == 1
    assert v1["allocated_students"] == 2
    assert v1["status"] == "REVIEW_REQUIRED"

    # Fetch room layout & collect occupied assignment IDs and free 3rd seat
    rooms_resp = api_client.get(f"/api/v1/allocations/{v1_id}/rooms")
    assert rooms_resp.status_code == 200
    seats = rooms_resp.json()[0]["benches"][0]["seat_slots"]
    occupied = [s for s in seats if s["is_occupied"]]
    empty = [s for s in seats if not s["is_occupied"]]
    assert len(occupied) == 2
    assert len(empty) == 1

    assign_a = occupied[0]["assignment_id"]
    assign_b = occupied[1]["assignment_id"]
    seat_a_before = occupied[0]["seat_position_id"]
    seat_b_before = occupied[1]["seat_position_id"]
    free_seat_id = empty[0]["seat_position_id"]

    # Attempt moving A onto B's occupied seat -> must fail with 409 Conflict
    dup_move = api_client.patch(
        f"/api/v1/allocations/{v1_id}/assignments/{assign_a}",
        json={"target_seat_position_id": seat_b_before, "reason": "Test duplicate seat guard"},
    )
    assert dup_move.status_code == 409

    # Move A onto free seat
    ok_move = api_client.patch(
        f"/api/v1/allocations/{v1_id}/assignments/{assign_a}",
        json={"target_seat_position_id": free_seat_id, "reason": "Accessibility accommodation"},
    )
    assert ok_move.status_code == 200

    # Atomic swap A and B
    swap_resp = api_client.post(
        f"/api/v1/allocations/{v1_id}/swap",
        json={"assignment_a_id": assign_a, "assignment_b_id": assign_b, "reason": "Swap seats"},
    )
    assert swap_resp.status_code == 200

    # Verify duplicate student assignment guard
    dup_student = api_client.post(
        f"/api/v1/allocations/{v1_id}/assignments",
        json={
            "student_id": occupied[0]["student_id"],
            "examination_subject_id": fx["mapping_id"],
            "seat_position_id": seat_a_before,
            "reason": "Should fail duplicate student",
        },
    )
    assert dup_student.status_code == 409

    # Remove assignment A, verify unallocated endpoint lists student, then re-assign manually
    rem_resp = api_client.request(
        "DELETE",
        f"/api/v1/allocations/{v1_id}/assignments/{assign_a}",
        json={"reason": "Temporary manual removal"},
    )
    assert rem_resp.status_code == 200
    assert rem_resp.json()["allocated_students"] == 1

    unalloc_resp = api_client.get(f"/api/v1/allocations/{v1_id}/unallocated")
    assert unalloc_resp.status_code == 200
    assert len(unalloc_resp.json()) == 1

    readd_resp = api_client.post(
        f"/api/v1/allocations/{v1_id}/assignments",
        json={
            "student_id": unalloc_resp.json()[0]["student_id"],
            "examination_subject_id": fx["mapping_id"],
            "seat_position_id": seat_a_before,
            "reason": "Reassign removed student",
        },
    )
    assert readd_resp.status_code == 201
    assert readd_resp.json()["allocated_students"] == 2

    # Regenerate v2 -> must preserve v1 intact and link supersedes_allocation_id
    regen_resp = api_client.post(
        f"/api/v1/allocations/{v1_id}/regenerate",
        json={"reason": "Re-run with serpentine traversal", "policy_options": {"traversal_order": "serpentine"}},
    )
    assert regen_resp.status_code == 201
    v2 = regen_resp.json()
    assert v2["version_number"] == 2
    assert v2["supersedes_allocation_id"] == v1_id

    v1_still_there = api_client.get(f"/api/v1/allocations/{v1_id}")
    assert v1_still_there.status_code == 200
    assert v1_still_there.json()["version_number"] == 1

    # Audit log on v1 has create, move, swap, remove, readd
    audit_resp = api_client.get(f"/api/v1/allocations/{v1_id}/audit")
    assert audit_resp.status_code == 200
    actions = [entry["action"] for entry in audit_resp.json()]
    assert "CREATE_ALLOCATION" in actions
    assert "MANUAL_SEAT_MOVE" in actions
    assert "MANUAL_SEAT_SWAP" in actions
    assert "MANUAL_ASSIGNMENT_REMOVED" in actions
    assert "MANUAL_ASSIGNMENT_ADDED" in actions
