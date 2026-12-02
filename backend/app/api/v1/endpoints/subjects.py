"""Reusable Subject master REST endpoints under /api/v1/subjects."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.common import PaginatedResponse
from app.schemas.examination import SubjectCreate, SubjectResponse, SubjectUpdate
from app.services.subject_service import SubjectService

router = APIRouter(
    prefix="/subjects",
    tags=["Subjects"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_subject_service() -> SubjectService:
    return SubjectService()


@router.get("", response_model=PaginatedResponse[SubjectResponse], summary="List reusable subjects")
def list_subjects(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[SubjectService, Depends(get_subject_service)],
    search: str | None = Query(default=None),
    branch_id: uuid.UUID | None = Query(default=None),
    semester: int | None = Query(default=None, ge=1, le=16),
    category: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    sort_by: str = Query(default="code", pattern="^(code|name|semester|category|created_at)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
) -> PaginatedResponse[SubjectResponse]:
    return service.list_subjects(
        session,
        search=search,
        branch_id=branch_id,
        semester=semester,
        category=category,
        is_active=is_active,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED, summary="Create a reusable subject")
def create_subject(
    payload: SubjectCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[SubjectService, Depends(get_subject_service)],
) -> SubjectResponse:
    return service.create_subject(session, payload)


@router.get("/{subject_id}", response_model=SubjectResponse, summary="Get subject details")
def get_subject(
    subject_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[SubjectService, Depends(get_subject_service)],
) -> SubjectResponse:
    return service.get_subject(session, subject_id)


@router.put("/{subject_id}", response_model=SubjectResponse, summary="Update a subject")
def update_subject(
    subject_id: uuid.UUID,
    payload: SubjectUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[SubjectService, Depends(get_subject_service)],
) -> SubjectResponse:
    return service.update_subject(session, subject_id, payload)


@router.delete("/{subject_id}", response_model=SubjectResponse, summary="Safely deactivate a subject")
def deactivate_subject(
    subject_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[SubjectService, Depends(get_subject_service)],
) -> SubjectResponse:
    return service.deactivate_subject(session, subject_id)
