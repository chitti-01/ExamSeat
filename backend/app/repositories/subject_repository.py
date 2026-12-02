"""Repository for reusable Subject master persistence."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.subject import Subject


class SubjectRepository:
    """Encapsulates SQLAlchemy queries for Subject records."""

    def list_subjects(
        self,
        session: Session,
        *,
        search: str | None = None,
        branch_id: uuid.UUID | None = None,
        semester: int | None = None,
        category: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "code",
        sort_order: str = "asc",
    ) -> tuple[list[Subject], int]:
        stmt = select(Subject).options(joinedload(Subject.branch))
        count_stmt = select(func.count(Subject.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(or_(Subject.code.ilike(term), Subject.name.ilike(term)))
        if branch_id is not None:
            filters.append(Subject.branch_id == branch_id)
        if semester is not None:
            filters.append(Subject.semester == semester)
        if category:
            filters.append(Subject.category == category.strip().lower().replace(" ", "_"))
        if is_active is not None:
            filters.append(Subject.is_active.is_(is_active))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_columns = {
            "code": Subject.code,
            "name": Subject.name,
            "semester": Subject.semester,
            "category": Subject.category,
            "created_at": Subject.created_at,
        }
        sort_col = sort_columns.get(sort_by, Subject.code)
        order_expr = sort_col.desc() if sort_order.lower() == "desc" else sort_col.asc()

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(order_expr, Subject.code.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .unique()
            .scalars()
            .all()
        )
        return items, total

    def get_by_id(self, session: Session, subject_id: uuid.UUID) -> Subject | None:
        return session.execute(
            select(Subject).options(joinedload(Subject.branch)).where(Subject.id == subject_id)
        ).unique().scalar_one_or_none()

    def get_by_code(self, session: Session, code: str) -> Subject | None:
        normalized = "".join(code.strip().upper().split())
        return session.execute(
            select(Subject).options(joinedload(Subject.branch)).where(Subject.code == normalized)
        ).unique().scalar_one_or_none()

    def create(self, session: Session, subject: Subject) -> Subject:
        session.add(subject)
        session.flush()
        session.expire(subject, ["branch"])
        return self.get_by_id(session, subject.id) or subject

    def update(self, session: Session, subject: Subject) -> Subject:
        session.add(subject)
        session.flush()
        session.expire(subject, ["branch"])
        return self.get_by_id(session, subject.id) or subject
