"""Repository for configurable Branch master persistence."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.branch import Branch


class BranchRepository:
    """Encapsulates SQLAlchemy queries for Branch master records."""

    def list_branches(
        self,
        session: Session,
        *,
        search: str | None = None,
        is_active: bool | None = None,
        page: int = 1,
        page_size: int = 50,
        sort_by: str = "code",
        sort_order: str = "asc",
    ) -> tuple[list[Branch], int]:
        stmt = select(Branch)
        count_stmt = select(func.count(Branch.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Branch.code.ilike(term),
                    Branch.name.ilike(term),
                    Branch.display_name.ilike(term),
                )
            )
        if is_active is not None:
            filters.append(Branch.is_active.is_(is_active))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_columns = {
            "code": Branch.code,
            "name": Branch.name,
            "display_name": Branch.display_name,
            "created_at": Branch.created_at,
        }
        sort_col = sort_columns.get(sort_by, Branch.code)
        order_expr = sort_col.desc() if sort_order.lower() == "desc" else sort_col.asc()

        total = int(session.execute(count_stmt).scalar_one())
        items = list(
            session.execute(
                stmt.order_by(order_expr, Branch.code.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, total

    def list_all(self, session: Session) -> list[Branch]:
        return list(session.execute(select(Branch).order_by(Branch.code.asc())).scalars().all())

    def get_by_id(self, session: Session, branch_id: uuid.UUID) -> Branch | None:
        return session.get(Branch, branch_id)

    def get_by_code(self, session: Session, code: str) -> Branch | None:
        normalized = code.strip().upper()
        return session.execute(select(Branch).where(Branch.code == normalized)).scalar_one_or_none()

    def create(self, session: Session, branch: Branch) -> Branch:
        session.add(branch)
        session.flush()
        session.refresh(branch)
        return branch

    def update(self, session: Session, branch: Branch) -> Branch:
        session.add(branch)
        session.flush()
        session.refresh(branch)
        return branch
