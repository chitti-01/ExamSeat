"""Branch master REST endpoints under /api/v1/branches."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.branch import BranchCreate, BranchResponse, BranchUpdate
from app.schemas.common import PaginatedResponse
from app.services.branch_service import BranchService

router = APIRouter(
    prefix="/branches",
    tags=["Branches"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_branch_service() -> BranchService:
    """Dependency returning BranchService."""
    return BranchService()


@router.get("", response_model=PaginatedResponse[BranchResponse], summary="List configurable branches")
def list_branches(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BranchService, Depends(get_branch_service)],
    search: str | None = Query(default=None, description="Search by branch code, name, or display name."),
    is_active: bool | None = Query(default=None, description="Filter by active status."),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    sort_by: str = Query(default="code", pattern="^(code|name|display_name|created_at)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
) -> PaginatedResponse[BranchResponse]:
    return service.list_branches(
        session,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post(
    "",
    response_model=BranchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a configurable branch",
)
def create_branch(
    payload: BranchCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BranchService, Depends(get_branch_service)],
) -> BranchResponse:
    return service.create_branch(session, payload)


@router.put("/{branch_id}", response_model=BranchResponse, summary="Update a branch")
def update_branch(
    branch_id: uuid.UUID,
    payload: BranchUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BranchService, Depends(get_branch_service)],
) -> BranchResponse:
    return service.update_branch(session, branch_id, payload)
