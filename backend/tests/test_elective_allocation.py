"""Unit tests for elective-group allocation, overflow report_conflict, split_across_rooms, and V-06 room isolation."""

from datetime import date, time

from sqlalchemy.orm import Session

from app.models.bench import Bench
from app.models.block import Block
from app.models.branch import Branch
from app.models.elective_group import ElectiveGroup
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


def _seed_elective_fixture(db_session: Session) -> dict[str, object]:
    b1 = Branch(code="208", name="Computer Science", display_name="CSE")
    b2 = Branch(code="209", name="Information Science", display_name="ISE")
    db_session.add_all([b1, b2])
    db_session.flush()

    block = Block(code="EBLK", name="Elective Block", is_active=True)
    db_session.add(block)
    db_session.flush()

    # Room R1: 4 active seats; Room R2: 3 active seats
    r1 = Room(block_id=block.id, room_number="201", floor_number=2, room_type="classroom", is_active=True)
    r2 = Room(block_id=block.id, room_number="202", floor_number=2, room_type="classroom", is_active=True)
    db_session.add_all([r1, r2])
    db_session.flush()

    b_r1_a = Bench(room_id=r1.id, bench_number="A1", bench_type="two_seater", seat_count=2, row_number=1, column_number=1, is_active=True)
    b_r1_b = Bench(room_id=r1.id, bench_number="A2", bench_type="two_seater", seat_count=2, row_number=1, column_number=2, is_active=True)
    b_r2_a = Bench(room_id=r2.id, bench_number="B1", bench_type="three_seater", seat_count=3, row_number=1, column_number=1, is_active=True)
    db_session.add_all([b_r1_a, b_r1_b, b_r2_a])
    db_session.flush()

    db_session.add_all([
        SeatPosition(bench_id=b_r1_a.id, position_index=1, position_label="LEFT", seat_number="A1-S1", is_active=True),
        SeatPosition(bench_id=b_r1_a.id, position_index=2, position_label="RIGHT", seat_number="A1-S2", is_active=True),
        SeatPosition(bench_id=b_r1_b.id, position_index=1, position_label="LEFT", seat_number="A2-S1", is_active=True),
        SeatPosition(bench_id=b_r1_b.id, position_index=2, position_label="RIGHT", seat_number="A2-S2", is_active=True),
        SeatPosition(bench_id=b_r2_a.id, position_index=1, position_label="LEFT", seat_number="B1-S1", is_active=True),
        SeatPosition(bench_id=b_r2_a.id, position_index=2, position_label="MIDDLE", seat_number="B1-S2", is_active=True),
        SeatPosition(bench_id=b_r2_a.id, position_index=3, position_label="RIGHT", seat_number="B1-S3", is_active=True),
    ])

    exam = Examination(
        code="EL-2026",
        name="Open Elective Examination",
        exam_type="see",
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
        exam_date=date(2026, 12, 12),
        session_name="Afternoon Elective",
        session_type="AN",
        start_time=time(14, 0),
        end_time=time(17, 0),
        status="scheduled",
        is_active=True,
    )
    db_session.add(sess)
    db_session.flush()

    sub_cloud = Subject(code="OE701", name="Cloud Systems", category="elective", is_active=True)
    sub_ml = Subject(code="OE702", name="Applied ML", category="elective", is_active=True)
    db_session.add_all([sub_cloud, sub_ml])
    db_session.flush()

    map_cloud = ExaminationSubject(examination_id=exam.id, subject_id=sub_cloud.id, session_id=sess.id, is_active=True)
    map_ml = ExaminationSubject(examination_id=exam.id, subject_id=sub_ml.id, session_id=sess.id, is_active=True)
    db_session.add_all([map_cloud, map_ml])
    db_session.flush()

    eg_cloud = ElectiveGroup(
        examination_id=exam.id,
        examination_subject_id=map_cloud.id,
        group_code="EG-CLOUD",
        group_name="Cloud Multi-Branch Cohort",
        grouping_policy="same_room_preferred",
        overflow_policy="report_conflict",
        is_active=True,
    )
    eg_ml = ElectiveGroup(
        examination_id=exam.id,
        examination_subject_id=map_ml.id,
        group_code="EG-ML",
        group_name="Applied ML Cohort",
        grouping_policy="same_room_preferred",
        overflow_policy="report_conflict",
        is_active=True,
    )
    db_session.add_all([eg_cloud, eg_ml])
    db_session.flush()

    # 5 students in EG-CLOUD (larger than largest 4-seat room -> tests overflow!) + 2 in EG-ML
    students = []
    for i in range(1, 6):
        st = Student(
            usn=f"208241000{i}",
            first_name="Cloud",
            last_name=str(i),
            full_name=f"Cloud Student {i}",
            branch_id=b1.id if i <= 3 else b2.id,
            admission_year=2024,
            semester=7,
            is_active=True,
        )
        db_session.add(st)
        students.append(st)
    ml1 = Student(usn="2092420001", first_name="ML", last_name="1", full_name="ML Student 1", branch_id=b2.id, admission_year=2024, semester=7, is_active=True)
    ml2 = Student(usn="2092420002", first_name="ML", last_name="2", full_name="ML Student 2", branch_id=b1.id, admission_year=2024, semester=7, is_active=True)
    db_session.add_all([ml1, ml2])
    db_session.flush()

    for st in students:
        db_session.add(
            StudentEligibility(
                student_id=st.id,
                examination_id=exam.id,
                subject_id=sub_cloud.id,
                examination_subject_id=map_cloud.id,
                session_id=sess.id,
                elective_group_id=eg_cloud.id,
                eligibility_status="eligible",
                validation_status="validated",
                is_active=True,
            )
        )
    for st in (ml1, ml2):
        db_session.add(
            StudentEligibility(
                student_id=st.id,
                examination_id=exam.id,
                subject_id=sub_ml.id,
                examination_subject_id=map_ml.id,
                session_id=sess.id,
                elective_group_id=eg_ml.id,
                eligibility_status="eligible",
                validation_status="validated",
                is_active=True,
            )
        )
    db_session.commit()
    return {"session_id": sess.id, "r1_id": r1.id, "r2_id": r2.id}


def test_elective_default_report_conflict_does_not_silently_split(db_session: Session) -> None:
    fx = _seed_elective_fixture(db_session)
    orch = AllocationOrchestrator()

    # Safe default: report_conflict (V-05) & single elective per room (V-06)
    preview = orch.generate_preview(
        db_session,
        AllocationPreviewRequest(
            examination_session_id=fx["session_id"],  # type: ignore[arg-type]
            allocation_type="elective",
            policy_options=ProvisionalPolicyOptions(
                elective_overflow_policy="report_conflict",
                allow_multiple_electives_per_room=False,
            ),
        ),
    )

    # EG-ML (2 students) fits cleanly inside R2 (3 seats); EG-CLOUD (5 students) exceeds max room (4) and reports conflict!
    assert preview.total_eligible_students == 7
    assert preview.allocated_students == 2
    assert preview.unallocated_students == 5
    assert any(c.conflict_code == "ELECTIVE_OVERFLOW_CONFLICT" and c.rule_id == "V-05" for c in preview.conflicts)

    cloud_summary = next(g for g in preview.elective_groups if g.group_code == "EG-CLOUD")
    assert cloud_summary.overflow_count > 0
    assert cloud_summary.assigned_count == 0
    assert cloud_summary.conflict_explanation is not None

    ml_summary = next(g for g in preview.elective_groups if g.group_code == "EG-ML")
    assert ml_summary.assigned_count == 2
    assert len(ml_summary.assigned_room_ids) == 1


def test_elective_provisional_split_across_rooms_flags_v05(db_session: Session) -> None:
    fx = _seed_elective_fixture(db_session)
    orch = AllocationOrchestrator()

    preview = orch.generate_preview(
        db_session,
        AllocationPreviewRequest(
            examination_session_id=fx["session_id"],  # type: ignore[arg-type]
            allocation_type="elective",
            policy_options=ProvisionalPolicyOptions(
                elective_overflow_policy="split_across_rooms",
                allow_multiple_electives_per_room=True,
            ),
        ),
    )

    # Now all 7 students fit across R1 (4) + R2 (3), while explicitly flagging V-05 & V-06 provisional warnings
    assert preview.allocated_students == 7
    assert preview.unallocated_students == 0
    assert any(c.conflict_code == "PROVISIONAL_ELECTIVE_SPLIT" and c.rule_id == "V-05" for c in preview.conflicts)
