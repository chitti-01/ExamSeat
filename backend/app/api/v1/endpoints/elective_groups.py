"""Elective Group REST endpoints under /api/v1/elective-groups."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.common import PaginatedResponse
from app.schemas.examination import ElectiveGroupCreate, ElectiveGroupResponse, ElectiveGroupUpdate
from app.services.eligibility_service import EligibilityService

router = APIRouter(
    prefix="/elective-groups",
    tags=["Elective Groups"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_eligibility_service() -> EligibilityService:
    return EligibilityService()


@router.get("", response_model=PaginatedResponse[ElectiveGroupResponse], summary="List elective groups")
def list_elective_groups(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
    examination_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> PaginatedResponse[ElectiveGroupResponse]:
    return service.list_elective_groups(
        session,
        examination_id=examination_id,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ElectiveGroupResponse, status_code=status.HTTP_201_CREATED, summary="Create an elective group")
def create_elective_group(
    payload: ElectiveGroupCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> ElectiveGroupResponse:
    return service.create_elective_group(session, payload)


@router.get("/{group_id}", response_model=ElectiveGroupResponse, summary="Get elective group with multi-branch breakdown")
def get_elective_group(
    group_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> ElectiveGroupResponse:
    return service.get_elective_group(session, group_id)


@router.put("/{group_id}", response_model=ElectiveGroupResponse, summary="Update an elective group")
def update_elective_group(
    group_id: uuid.UUID,
    payload: ElectiveGroupUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> ElectiveGroupResponse:
    return service.update_elective_group(session, group_id, payload)


@router.delete("/{group_id}", response_model=ElectiveGroupResponse, summary="Deactivate an elective group")
def deactivate_elective_group(
    group_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> ElectiveGroupResponse:
    return service.deactivate_elective_group(session, group_id)
