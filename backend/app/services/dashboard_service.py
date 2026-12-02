"""Aggregated operational metrics and dashboard summary queries without N+1 overhead."""

from datetime import date

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.allocation_conflict import AllocationConflict
from app.models.bench import Bench
from app.models.block import Block
from app.models.branch import Branch
from app.models.examination import Examination
from app.models.examination_import import ExaminationImport
from app.models.examination_session import ExaminationSession
from app.models.examination_subject import ExaminationSubject
from app.models.generated_report import GeneratedReport
from app.models.room import Room
from app.models.seat_position import SeatPosition
from app.models.seating_allocation import SeatingAllocation
from app.models.seating_assignment import SeatingAssignment
from app.models.student import Student
from app.models.student_eligibility import StudentEligibility
from app.models.student_import import StudentImport
from app.models.subject import Subject
from app.models.system_audit_log import SystemAuditLog
from app.models.user import User
from app.schemas.auth import SystemAuditLogResponse
from app.schemas.dashboard import (
    ConflictHighlightItem,
    DashboardCounts,
    DashboardSummaryResponse,
    RecentImportItem,
    RoomUtilizationItem,
    SubjectDistributionItem,
    UpcomingSessionItem,
)

ACTIVE_ALLOCATION_STATUSES = ("GENERATED", "REVIEW_REQUIRED", "APPROVED", "PUBLISHED")


class DashboardService:
    """Computes live PostgreSQL/SQLAlchemy summary metrics for the operational dashboard."""

    def get_summary(self, db: Session, *, actor: User) -> DashboardSummaryResponse:
        today = date.today()

        total_students = int(db.execute(select(func.count(Student.id))).scalar_one())
        active_students = int(
            db.execute(select(func.count(Student.id)).where(Student.is_active.is_(True))).scalar_one()
        )
        total_branches = int(db.execute(select(func.count(Branch.id))).scalar_one())
        active_branches = int(
            db.execute(select(func.count(Branch.id)).where(Branch.is_active.is_(True))).scalar_one()
        )
        total_blocks = int(db.execute(select(func.count(Block.id))).scalar_one())
        active_blocks = int(
            db.execute(select(func.count(Block.id)).where(Block.is_active.is_(True))).scalar_one()
        )
        total_rooms = int(db.execute(select(func.count(Room.id))).scalar_one())
        active_rooms = int(
            db.execute(select(func.count(Room.id)).where(Room.is_active.is_(True))).scalar_one()
        )

        # Calculated active physical seats across active rooms & active benches
        total_active_seats = int(
            db.execute(
                select(func.count(SeatPosition.id))
                .join(Bench, SeatPosition.bench_id == Bench.id)
                .join(Room, Bench.room_id == Room.id)
                .where(
                    SeatPosition.is_active.is_(True),
                    Bench.is_active.is_(True),
                    Room.is_active.is_(True),
                )
            ).scalar_one()
        )

        total_examinations = int(
            db.execute(
                select(func.count(Examination.id)).where(Examination.status != "archived")
            ).scalar_one()
        )
        upcoming_examinations = int(
            db.execute(
                select(func.count(Examination.id)).where(
                    Examination.is_active.is_(True),
                    Examination.status.in_(("draft", "scheduled", "active")),
                    Examination.end_date >= today,
                )
            ).scalar_one()
        )
        active_sessions = int(
            db.execute(
                select(func.count(ExaminationSession.id)).where(
                    ExaminationSession.is_active.is_(True),
                    ExaminationSession.status.in_(("scheduled", "active")),
                )
            ).scalar_one()
        )

        eligible_students = int(
            db.execute(
                select(func.count(func.distinct(StudentEligibility.student_id))).where(
                    StudentEligibility.is_active.is_(True),
                    StudentEligibility.eligibility_status == "eligible",
                )
            ).scalar_one()
        )

        # Latest non-archived allocation per (session, allocation_type) or active allocations
        active_allocs = list(
            db.execute(
                select(SeatingAllocation)
                .where(SeatingAllocation.status.in_(ACTIVE_ALLOCATION_STATUSES))
                .order_by(SeatingAllocation.created_at.desc())
            )
            .scalars()
            .all()
        )

        # Pick latest active allocation per examination_session_id
        latest_by_session: dict = {}
        for alloc in active_allocs:
            if alloc.examination_session_id not in latest_by_session:
                latest_by_session[alloc.examination_session_id] = alloc

        latest_allocs = list(latest_by_session.values())
        allocated_students = sum(a.allocated_students for a in latest_allocs)
        unallocated_students = sum(a.unallocated_students for a in latest_allocs)
        denom = allocated_students + unallocated_students
        completion_pct = round((allocated_students / denom) * 100.0, 1) if denom > 0 else 0.0

        pending_approvals = int(
            db.execute(
                select(func.count(SeatingAllocation.id)).where(
                    SeatingAllocation.status.in_(("GENERATED", "REVIEW_REQUIRED"))
                )
            ).scalar_one()
        )
        open_conflicts = int(
            db.execute(
                select(func.count(AllocationConflict.id))
                .join(SeatingAllocation, AllocationConflict.allocation_id == SeatingAllocation.id)
                .where(
                    AllocationConflict.resolution_status == "open",
                    SeatingAllocation.status != "ARCHIVED",
                )
            ).scalar_one()
        )
        generated_reports = int(db.execute(select(func.count(GeneratedReport.id))).scalar_one())

        # Allocation status breakdown
        status_rows = db.execute(
            select(SeatingAllocation.status, func.count(SeatingAllocation.id)).group_by(SeatingAllocation.status)
        ).all()
        status_breakdown = {str(row[0]): int(row[1]) for row in status_rows}

        # Upcoming sessions (up to 8) with grouped subject & eligibility counts
        session_rows = db.execute(
            select(ExaminationSession, Examination.code, Examination.name)
            .join(Examination, ExaminationSession.examination_id == Examination.id)
            .where(ExaminationSession.is_active.is_(True), Examination.is_active.is_(True))
            .order_by(ExaminationSession.exam_date.asc(), ExaminationSession.start_time.asc())
            .limit(8)
        ).all()
        sess_ids = [row[0].id for row in session_rows]
        subj_counts_map: dict = {}
        elig_counts_map: dict = {}
        if sess_ids:
            subj_counts_map = {
                row[0]: int(row[1])
                for row in db.execute(
                    select(ExaminationSubject.session_id, func.count(ExaminationSubject.id))
                    .where(ExaminationSubject.session_id.in_(sess_ids), ExaminationSubject.is_active.is_(True))
                    .group_by(ExaminationSubject.session_id)
                ).all()
            }
            elig_counts_map = {
                row[0]: int(row[1])
                for row in db.execute(
                    select(StudentEligibility.session_id, func.count(func.distinct(StudentEligibility.student_id)))
                    .where(
                        StudentEligibility.session_id.in_(sess_ids),
                        StudentEligibility.is_active.is_(True),
                        StudentEligibility.eligibility_status == "eligible",
                    )
                    .group_by(StudentEligibility.session_id)
                ).all()
            }

        upcoming_sessions = [
            UpcomingSessionItem(
                session_id=sess.id,
                examination_id=sess.examination_id,
                examination_code=exam_code,
                examination_name=exam_name,
                exam_date=sess.exam_date,
                session_name=sess.session_name,
                session_type=sess.session_type,
                start_time=sess.start_time,
                end_time=sess.end_time,
                mapped_subjects_count=subj_counts_map.get(sess.id, 0),
                eligible_students_count=elig_counts_map.get(sess.id, 0),
                latest_allocation_status=(
                    latest_by_session[sess.id].status if sess.id in latest_by_session else None
                ),
                is_provisional=(
                    latest_by_session[sess.id].is_provisional if sess.id in latest_by_session else False
                ),
            )
            for sess, exam_code, exam_name in session_rows
        ]

        # Room utilization (active rooms ordered by utilization desc, using latest allocation)
        room_cap_rows = db.execute(
            select(
                Room.id,
                Block.code,
                Room.room_number,
                Room.room_name,
                func.count(SeatPosition.id),
            )
            .join(Block, Room.block_id == Block.id)
            .outerjoin(Bench, (Bench.room_id == Room.id) & Bench.is_active.is_(True))
            .outerjoin(SeatPosition, (SeatPosition.bench_id == Bench.id) & SeatPosition.is_active.is_(True))
            .where(Room.is_active.is_(True))
            .group_by(Room.id, Block.code, Room.room_number, Room.room_name)
            .order_by(Block.code.asc(), Room.room_number.asc())
        ).all()

        occupied_by_room: dict = {}
        if latest_allocs:
            latest_alloc_ids = [a.id for a in latest_allocs]
            occ_rows = db.execute(
                select(SeatingAssignment.room_id, func.count(SeatingAssignment.id))
                .where(SeatingAssignment.allocation_id.in_(latest_alloc_ids))
                .group_by(SeatingAssignment.room_id)
            ).all()
            occupied_by_room = {row[0]: int(row[1]) for row in occ_rows}

        room_utilization = [
            RoomUtilizationItem(
                room_id=rm_id,
                block_code=b_code,
                room_number=rm_num,
                room_name=rm_name,
                active_capacity=int(cap or 0),
                occupied_seats=occupied_by_room.get(rm_id, 0),
                utilization_pct=(
                    round(min(100.0, (occupied_by_room.get(rm_id, 0) / int(cap)) * 100.0), 1)
                    if cap and int(cap) > 0
                    else 0.0
                ),
            )
            for rm_id, b_code, rm_num, rm_name, cap in room_cap_rows
        ]
        if actor.role == "INVIGILATOR" and actor.assigned_room_ids:
            allowed_set = {str(rid) for rid in actor.assigned_room_ids}
            room_utilization = [item for item in room_utilization if str(item.room_id) in allowed_set]
        room_utilization.sort(key=lambda item: (-item.occupied_seats, item.block_code, item.room_number))
        room_utilization = room_utilization[:10]

        # Subject-wise distribution (eligible vs allocated in active latest allocations)
        subj_elig_rows = db.execute(
            select(
                Subject.id,
                Subject.code,
                Subject.name,
                Subject.category,
                func.count(
                    case(
                        (
                            StudentEligibility.is_active.is_(True)
                            & (StudentEligibility.eligibility_status == "eligible"),
                            StudentEligibility.id,
                        )
                    )
                ),
            )
            .join(StudentEligibility, StudentEligibility.subject_id == Subject.id)
            .group_by(Subject.id, Subject.code, Subject.name, Subject.category)
            .order_by(Subject.code.asc())
            .limit(10)
        ).all()

        alloc_by_subj: dict = {}
        if latest_allocs:
            latest_alloc_ids = [a.id for a in latest_allocs]
            asgn_rows = db.execute(
                select(ExaminationSubject.subject_id, func.count(SeatingAssignment.id))
                .join(ExaminationSubject, SeatingAssignment.examination_subject_id == ExaminationSubject.id)
                .where(SeatingAssignment.allocation_id.in_(latest_alloc_ids))
                .group_by(ExaminationSubject.subject_id)
            ).all()
            alloc_by_subj = {row[0]: int(row[1]) for row in asgn_rows}

        subject_distribution = [
            SubjectDistributionItem(
                subject_id=sid,
                subject_code=scode,
                subject_name=sname,
                category=scat,
                eligible_count=int(ecnt or 0),
                allocated_count=alloc_by_subj.get(sid, 0),
            )
            for sid, scode, sname, scat, ecnt in subj_elig_rows
        ]

        # Combined recent imports (student + eligibility)
        recent_student_imports = list(
            db.execute(select(StudentImport).order_by(StudentImport.created_at.desc()).limit(5))
            .scalars()
            .all()
        )
        recent_exam_imports = list(
            db.execute(select(ExaminationImport).order_by(ExaminationImport.created_at.desc()).limit(5))
            .scalars()
            .all()
        )
        recent_imports = [
            RecentImportItem(
                id=imp.id,
                import_kind="student",
                filename=imp.original_filename,
                status=imp.status,
                total_rows=imp.total_rows,
                inserted_count=imp.inserted_count,
                failed_count=imp.failed_count,
                created_at=imp.created_at,
            )
            for imp in recent_student_imports
        ] + [
            RecentImportItem(
                id=imp.id,
                import_kind="eligibility",
                filename=imp.original_filename,
                status=imp.status,
                total_rows=imp.total_rows,
                inserted_count=imp.inserted_count,
                failed_count=imp.failed_count,
                created_at=imp.created_at,
            )
            for imp in recent_exam_imports
        ]
        recent_imports.sort(key=lambda i: i.created_at, reverse=True)
        recent_imports = recent_imports[:6]

        # Open conflict highlights
        conflict_rows = db.execute(
            select(AllocationConflict, SeatingAllocation.allocation_name)
            .join(SeatingAllocation, AllocationConflict.allocation_id == SeatingAllocation.id)
            .where(
                AllocationConflict.resolution_status == "open",
                SeatingAllocation.status != "ARCHIVED",
            )
            .order_by(AllocationConflict.created_at.desc())
            .limit(6)
        ).all()
        open_conflict_highlights = [
            ConflictHighlightItem(
                conflict_id=conf.id,
                allocation_id=conf.allocation_id,
                allocation_name=alloc_name,
                conflict_code=conf.conflict_code,
                severity=conf.severity,
                rule_id=conf.rule_id,
                message=conf.message,
                created_at=conf.created_at,
            )
            for conf, alloc_name in conflict_rows
        ]

        # Audit logs (SUPER_ADMIN and EXAM_CONTROLLER only)
        recent_audit_logs: list[SystemAuditLogResponse] = []
        if actor.role in ("SUPER_ADMIN", "EXAM_CONTROLLER"):
            audit_rows = list(
                db.execute(select(SystemAuditLog).order_by(SystemAuditLog.created_at.desc()).limit(8))
                .scalars()
                .all()
            )
            recent_audit_logs = [SystemAuditLogResponse.model_validate(log) for log in audit_rows]

        return DashboardSummaryResponse(
            counts=DashboardCounts(
                total_students=total_students,
                active_students=active_students,
                total_branches=total_branches,
                active_branches=active_branches,
                total_blocks=total_blocks,
                active_blocks=active_blocks,
                total_rooms=total_rooms,
                active_rooms=active_rooms,
                total_active_seats=total_active_seats,
                total_examinations=total_examinations,
                upcoming_examinations=upcoming_examinations,
                active_sessions=active_sessions,
                eligible_students=eligible_students,
                allocated_students=allocated_students,
                unallocated_students=unallocated_students,
                allocation_completion_pct=completion_pct,
                pending_approvals=pending_approvals,
                open_conflicts=open_conflicts,
                generated_reports=generated_reports,
            ),
            upcoming_sessions=upcoming_sessions,
            room_utilization=room_utilization,
            subject_distribution=subject_distribution,
            allocation_status_breakdown=status_breakdown,
            recent_imports=recent_imports,
            recent_audit_logs=recent_audit_logs,
            open_conflict_highlights=open_conflict_highlights,
        )
