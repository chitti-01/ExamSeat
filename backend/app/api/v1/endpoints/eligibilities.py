"""Examination Student Eligibility REST endpoints under /api/v1/eligibilities."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.common import PaginatedResponse
from app.schemas.examination import (
    StudentEligibilityCreate,
    StudentEligibilityResponse,
    StudentEligibilityUpdate,
)
from app.services.eligibility_service import EligibilityService

router = APIRouter(
    prefix="/eligibilities",
    tags=["Student Eligibilities"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_eligibility_service() -> EligibilityService:
    return EligibilityService()


@router.get("", response_model=PaginatedResponse[StudentEligibilityResponse], summary="List examination student eligibilities")
def list_eligibilities(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
    examination_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    session_id: uuid.UUID | None = Query(default=None),
    elective_group_id: uuid.UUID | None = Query(default=None),
    branch_id: uuid.UUID | None = Query(default=None),
    eligibility_status: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> PaginatedResponse[StudentEligibilityResponse]:
    return service.list_eligibilities(
        session,
        examination_id=examination_id,
        subject_id=subject_id,
        session_id=session_id,
        elective_group_id=elective_group_id,
        branch_id=branch_id,
        eligibility_status=eligibility_status,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=StudentEligibilityResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a student eligibility record",
)
def create_eligibility(
    payload: StudentEligibilityCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> StudentEligibilityResponse:
    return service.create_eligibility(session, payload)


@router.put("/{eligibility_id}", response_model=StudentEligibilityResponse, summary="Update student eligibility")
def update_eligibility(
    eligibility_id: uuid.UUID,
    payload: StudentEligibilityUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> StudentEligibilityResponse:
    return service.update_eligibility(session, eligibility_id, payload)


@router.delete("/{eligibility_id}", response_model=StudentEligibilityResponse, summary="Safely remove student eligibility without deleting master student")
def remove_eligibility(
    eligibility_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[EligibilityService, Depends(get_eligibility_service)],
) -> StudentEligibilityResponse:
    return service.remove_eligibility(session, eligibility_id)
