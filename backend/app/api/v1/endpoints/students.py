"""Reusable Student master REST endpoints under /api/v1/students."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentStatsResponse,
    StudentUpdate,
)
from app.services.student_service import StudentService

router = APIRouter(
    prefix="/students",
    tags=["Students"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_student_service(settings: Annotated[Settings, Depends(get_settings)]) -> StudentService:
    """Dependency returning StudentService."""
    return StudentService(settings=settings)


@router.get("", response_model=StudentListResponse, summary="List students with search, filters, sorting, and pagination")
def list_students(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentService, Depends(get_student_service)],
    search: str | None = Query(default=None, description="Search across USN or name."),
    usn: str | None = Query(default=None, description="Filter by USN substring."),
    name: str | None = Query(default=None, description="Filter by student name substring."),
    branch_id: uuid.UUID | None = Query(default=None, description="Filter by branch UUID."),
    branch_code: str | None = Query(default=None, description="Filter by branch code."),
    admission_year: int | None = Query(default=None, ge=1990, le=2100),
    semester: int | None = Query(default=None, ge=1, le=16),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="usn", pattern="^(usn|full_name|admission_year|semester|created_at|updated_at)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
) -> StudentListResponse:
    return service.list_students(
        session,
        search=search,
        usn=usn,
        name=name,
        branch_id=branch_id,
        branch_code=branch_code,
        admission_year=admission_year,
        semester=semester,
        is_active=is_active,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/stats", response_model=StudentStatsResponse, summary="Get student master statistics")
def get_student_stats(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentService, Depends(get_student_service)],
) -> StudentStatsResponse:
    return service.get_stats(session)


@router.get("/{student_id}", response_model=StudentResponse, summary="Get student details by ID")
def get_student(
    student_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentService, Depends(get_student_service)],
) -> StudentResponse:
    return service.get_student(session, student_id)


@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a student master record",
)
def create_student(
    payload: StudentCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentService, Depends(get_student_service)],
) -> StudentResponse:
    return service.create_student(session, payload)


@router.put("/{student_id}", response_model=StudentResponse, summary="Update a student master record")
def update_student(
    student_id: uuid.UUID,
    payload: StudentUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentService, Depends(get_student_service)],
) -> StudentResponse:
    return service.update_student(session, student_id, payload)


@router.delete("/{student_id}", response_model=StudentResponse, summary="Soft-deactivate a student record")
def deactivate_student(
    student_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentService, Depends(get_student_service)],
) -> StudentResponse:
    return service.deactivate_student(session, student_id)
