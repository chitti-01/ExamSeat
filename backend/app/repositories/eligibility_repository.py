"""Repository for StudentEligibility and ElectiveGroup persistence."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.branch import Branch
from app.models.elective_group import ElectiveGroup
from app.models.examination_subject import ExaminationSubject
from app.models.student import Student
from app.models.student_eligibility import StudentEligibility
from app.models.subject import Subject


class EligibilityRepository:
    """Encapsulates SQLAlchemy queries for StudentEligibility and ElectiveGroup records."""

    def list_eligibilities(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        session_id: uuid.UUID | None = None,
        elective_group_id: uuid.UUID | None = None,
        branch_id: uuid.UUID | None = None,
        eligibility_status: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[StudentEligibility], int]:
        stmt = (
            select(StudentEligibility)
            .join(StudentEligibility.student)
            .options(
                joinedload(StudentEligibility.student).joinedload(Student.branch),
                joinedload(StudentEligibility.examination),
                joinedload(StudentEligibility.subject),
                joinedload(StudentEligibility.session),
                joinedload(StudentEligibility.elective_group),
            )
        )
        count_stmt = select(func.count(StudentEligibility.id)).join(StudentEligibility.student)

        filters = []
        if examination_id is not None:
            filters.append(StudentEligibility.examination_id == examination_id)
        if subject_id is not None:
            filters.append(StudentEligibility.subject_id == subject_id)
        if session_id is not None:
            filters.append(StudentEligibility.session_id == session_id)
        if elective_group_id is not None:
            filters.append(StudentEligibility.elective_group_id == elective_group_id)
        if branch_id is not None:
            filters.append(Student.branch_id == branch_id)
        if eligibility_status:
            filters.append(StudentEligibility.eligibility_status == eligibility_status.strip().lower())
        if is_active is not None:
            filters.append(StudentEligibility.is_active.is_(is_active))
        if search:
            term = f"%{search.strip()}%"
            filters.append(or_(Student.usn.ilike(term), Student.full_name.ilike(term)))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(Student.usn.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .unique()
            .scalars()
            .all()
        )
        return items, total

    def get_by_id(self, session: Session, eligibility_id: uuid.UUID) -> StudentEligibility | None:
        return session.execute(
            select(StudentEligibility)
            .options(
                joinedload(StudentEligibility.student).joinedload(Student.branch),
                joinedload(StudentEligibility.examination),
                joinedload(StudentEligibility.subject),
                joinedload(StudentEligibility.session),
                joinedload(StudentEligibility.elective_group),
            )
            .where(StudentEligibility.id == eligibility_id)
        ).unique().scalar_one_or_none()

    def get_by_student_exam_subject(
        self,
        session: Session,
        student_id: uuid.UUID,
        examination_id: uuid.UUID,
        subject_id: uuid.UUID,
    ) -> StudentEligibility | None:
        return session.execute(
            select(StudentEligibility).where(
                StudentEligibility.student_id == student_id,
                StudentEligibility.examination_id == examination_id,
                StudentEligibility.subject_id == subject_id,
            )
        ).scalar_one_or_none()

    def get_by_student_ids_for_exam_subject(
        self,
        session: Session,
        examination_id: uuid.UUID,
        subject_id: uuid.UUID,
        student_ids: list[uuid.UUID],
    ) -> dict[uuid.UUID, StudentEligibility]:
        if not student_ids:
            return {}
        rows = (
            session.execute(
                select(StudentEligibility).where(
                    StudentEligibility.examination_id == examination_id,
                    StudentEligibility.subject_id == subject_id,
                    StudentEligibility.student_id.in_(student_ids),
                )
            )
            .scalars()
            .all()
        )
        return {row.student_id: row for row in rows}

    def create(self, session: Session, eligibility: StudentEligibility) -> StudentEligibility:
        session.add(eligibility)
        session.flush()
        return self.get_by_id(session, eligibility.id) or eligibility

    def update(self, session: Session, eligibility: StudentEligibility) -> StudentEligibility:
        session.add(eligibility)
        session.flush()
        session.expire(eligibility, ["student", "examination", "subject", "session", "elective_group"])
        return self.get_by_id(session, eligibility.id) or eligibility

    # --- Elective Groups ---

    def list_elective_groups(
        self,
        session: Session,
        *,
        examination_id: uuid.UUID | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ElectiveGroup], int]:
        stmt = select(ElectiveGroup).options(
            joinedload(ElectiveGroup.examination_subject).joinedload(ExaminationSubject.subject)
        )
        count_stmt = select(func.count(ElectiveGroup.id))

        filters = []
        if examination_id is not None:
            filters.append(ElectiveGroup.examination_id == examination_id)
        if is_active is not None:
            filters.append(ElectiveGroup.is_active.is_(is_active))
        if search:
            term = f"%{search.strip()}%"
            filters.append(or_(ElectiveGroup.group_code.ilike(term), ElectiveGroup.group_name.ilike(term)))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(ElectiveGroup.group_code.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .unique()
            .scalars()
            .all()
        )
        return items, total

    def get_elective_group_by_id(self, session: Session, group_id: uuid.UUID) -> ElectiveGroup | None:
        return session.execute(
            select(ElectiveGroup)
            .options(joinedload(ElectiveGroup.examination_subject).joinedload(ExaminationSubject.subject))
            .where(ElectiveGroup.id == group_id)
        ).unique().scalar_one_or_none()

    def get_elective_group_by_code(
        self,
        session: Session,
        examination_id: uuid.UUID,
        group_code: str,
    ) -> ElectiveGroup | None:
        normalized = "".join(group_code.strip().upper().split())
        return session.execute(
            select(ElectiveGroup).where(
                ElectiveGroup.examination_id == examination_id,
                ElectiveGroup.group_code == normalized,
            )
        ).scalar_one_or_none()

    def get_elective_branch_breakdown(
        self,
        session: Session,
        group_id: uuid.UUID,
        examination_subject_id: uuid.UUID,
    ) -> tuple[int, list[tuple[str, str, int]]]:
        """Aggregate eligible students linked either directly to group_id or to the mapped elective subject."""
        stmt = (
            select(Branch.code, Branch.display_name, func.count(StudentEligibility.id))
            .select_from(StudentEligibility)
            .join(StudentEligibility.student)
            .join(Student.branch)
            .where(
                StudentEligibility.is_active.is_(True),
                or_(
                    StudentEligibility.elective_group_id == group_id,
                    StudentEligibility.examination_subject_id == examination_subject_id,
                ),
            )
            .group_by(Branch.code, Branch.display_name)
            .order_by(Branch.code.asc())
        )
        rows = session.execute(stmt).all()
        breakdown = [(str(code), str(name), int(cnt)) for code, name, cnt in rows]
        total = sum(cnt for _, _, cnt in breakdown)
        return total, breakdown

    def create_elective_group(self, session: Session, group: ElectiveGroup) -> ElectiveGroup:
        session.add(group)
        session.flush()
        return self.get_elective_group_by_id(session, group.id) or group

    def update_elective_group(self, session: Session, group: ElectiveGroup) -> ElectiveGroup:
        session.add(group)
        session.flush()
        session.expire(group, ["examination_subject"])
        return self.get_elective_group_by_id(session, group.id) or group
