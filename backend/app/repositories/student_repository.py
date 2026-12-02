"""Repository for reusable Student master persistence and filtering."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.branch import Branch
from app.models.student import Student


class StudentRepository:
    """Encapsulates SQLAlchemy queries for Student master records."""

    def list_students(
        self,
        session: Session,
        *,
        search: str | None = None,
        usn: str | None = None,
        name: str | None = None,
        branch_id: uuid.UUID | None = None,
        branch_code: str | None = None,
        admission_year: int | None = None,
        semester: int | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "usn",
        sort_order: str = "asc",
    ) -> tuple[list[Student], int]:
        stmt = select(Student).options(joinedload(Student.branch))
        count_stmt = select(func.count(Student.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Student.usn.ilike(term),
                    Student.full_name.ilike(term),
                    Student.first_name.ilike(term),
                    Student.last_name.ilike(term),
                )
            )
        if usn:
            filters.append(Student.usn.ilike(f"%{usn.strip()}%"))
        if name:
            name_term = f"%{name.strip()}%"
            filters.append(
                or_(
                    Student.full_name.ilike(name_term),
                    Student.first_name.ilike(name_term),
                    Student.last_name.ilike(name_term),
                )
            )
        if branch_id is not None:
            filters.append(Student.branch_id == branch_id)
        if branch_code:
            normalized_code = branch_code.strip().upper()
            stmt = stmt.join(Student.branch)
            count_stmt = count_stmt.join(Student.branch)
            filters.append(Branch.code == normalized_code)
        if admission_year is not None:
            filters.append(Student.admission_year == admission_year)
        if semester is not None:
            filters.append(Student.semester == semester)
        if is_active is not None:
            filters.append(Student.is_active.is_(is_active))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_columns = {
            "usn": Student.usn,
            "full_name": Student.full_name,
            "admission_year": Student.admission_year,
            "semester": Student.semester,
            "created_at": Student.created_at,
            "updated_at": Student.updated_at,
        }
        sort_col = sort_columns.get(sort_by, Student.usn)
        order_expr = sort_col.desc() if sort_order.lower() == "desc" else sort_col.asc()

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(order_expr, Student.usn.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, total

    def get_stats(self, session: Session) -> dict[str, object]:
        total_students = int(session.execute(select(func.count(Student.id))).scalar_one())
        active_students = int(
            session.execute(select(func.count(Student.id)).where(Student.is_active.is_(True))).scalar_one()
        )
        inactive_students = total_students - active_students
        active_branches = int(
            session.execute(select(func.count(Branch.id)).where(Branch.is_active.is_(True))).scalar_one()
        )
        admission_years = list(
            session.execute(
                select(Student.admission_year).distinct().order_by(Student.admission_year.desc())
            )
            .scalars()
            .all()
        )
        return {
            "total_students": total_students,
            "active_students": active_students,
            "inactive_students": inactive_students,
            "active_branches": active_branches,
            "admission_years": admission_years,
        }

    def get_by_id(self, session: Session, student_id: uuid.UUID) -> Student | None:
        return session.execute(
            select(Student).options(joinedload(Student.branch)).where(Student.id == student_id)
        ).scalar_one_or_none()

    def get_by_usn(self, session: Session, usn: str) -> Student | None:
        normalized = "".join(usn.strip().upper().split())
        return session.execute(
            select(Student).options(joinedload(Student.branch)).where(Student.usn == normalized)
        ).scalar_one_or_none()

    def get_by_usns(self, session: Session, usns: list[str]) -> dict[str, Student]:
        if not usns:
            return {}
        students = (
            session.execute(
                select(Student).options(joinedload(Student.branch)).where(Student.usn.in_(usns))
            )
            .scalars()
            .all()
        )
        return {student.usn: student for student in students}

    def create(self, session: Session, student: Student) -> Student:
        session.add(student)
        session.flush()
        session.refresh(student)
        return self.get_by_id(session, student.id) or student

    def update(self, session: Session, student: Student) -> Student:
        session.add(student)
        session.flush()
        session.refresh(student)
        return self.get_by_id(session, student.id) or student
