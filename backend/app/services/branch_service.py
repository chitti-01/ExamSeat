"""Business service for configurable Branch master management."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.models.branch import Branch
from app.repositories.branch_repository import BranchRepository
from app.schemas.branch import BranchCreate, BranchResponse, BranchUpdate
from app.schemas.common import PaginatedResponse


class BranchService:
    """Handles validation, uniqueness enforcement, and persistence for Branches."""

    def __init__(self, repository: BranchRepository | None = None) -> None:
        self._repository = repository or BranchRepository()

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
    ) -> PaginatedResponse[BranchResponse]:
        items, total = self._repository.list_branches(
            session,
            search=search,
            is_active=is_active,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return PaginatedResponse.create(
            items=[BranchResponse.model_validate(branch) for branch in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def create_branch(self, session: Session, payload: BranchCreate) -> BranchResponse:
        existing = self._repository.get_by_code(session, payload.code)
        if existing is not None:
            raise ConflictError(
                f"Branch with code '{payload.code}' already exists.",
                details={"code": payload.code},
            )

        branch = Branch(
            code=payload.code,
            name=payload.name,
            display_name=payload.display_name,
            is_active=payload.is_active,
        )
        try:
            created = self._repository.create(session, branch)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                f"Branch with code '{payload.code}' already exists.",
                details={"code": payload.code},
            ) from exc

        return BranchResponse.model_validate(created)

    def update_branch(self, session: Session, branch_id: uuid.UUID, payload: BranchUpdate) -> BranchResponse:
        branch = self._repository.get_by_id(session, branch_id)
        if branch is None:
            raise ResourceNotFoundError(
                f"Branch '{branch_id}' was not found.",
                details={"branch_id": str(branch_id)},
            )

        if payload.code is not None and payload.code != branch.code:
            duplicate = self._repository.get_by_code(session, payload.code)
            if duplicate is not None and duplicate.id != branch_id:
                raise ConflictError(
                    f"Branch with code '{payload.code}' already exists.",
                    details={"code": payload.code},
                )
            branch.code = payload.code

        if payload.name is not None:
            branch.name = payload.name
        if payload.display_name is not None:
            branch.display_name = payload.display_name
        if payload.is_active is not None:
            branch.is_active = payload.is_active

        try:
            updated = self._repository.update(session, branch)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Branch update violates unique constraint.") from exc

        return BranchResponse.model_validate(updated)
