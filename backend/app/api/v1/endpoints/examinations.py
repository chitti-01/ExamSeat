"""Examinations, Sessions, and Examination-Subject Mapping REST endpoints."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.examination import (
    ExaminationCreate,
    ExaminationDeleteResponse,
    ExaminationResponse,
    ExaminationSessionCreate,
    ExaminationSessionResponse,
    ExaminationSessionUpdate,
    ExaminationStatsResponse,
    ExaminationSubjectCreate,
    ExaminationSubjectDeleteResponse,
    ExaminationSubjectResponse,
    ExaminationSubjectUpdate,
    ExaminationUpdate,
)
from app.services.examination_service import ExaminationService

router = APIRouter(prefix="/examinations", tags=["Examinations"])
sessions_router = APIRouter(prefix="/examination-sessions", tags=["Examination Sessions"])
mappings_router = APIRouter(prefix="/examination-subjects", tags=["Examination Subjects"])


def get_examination_service() -> ExaminationService:
    return ExaminationService()


# --- Examinations ---


@router.get("", response_model=PaginatedResponse[ExaminationResponse], summary="List examinations")
def list_examinations(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
    search: str | None = Query(default=None),
    exam_type: str | None = Query(default=None),
    academic_year: str | None = Query(default=None),
    semester: int | None = Query(default=None, ge=1, le=16),
    status_filter: str | None = Query(default=None, alias="status"),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    sort_by: str = Query(default="start_date", pattern="^(code|name|start_date|end_date|academic_year|created_at)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
) -> PaginatedResponse[ExaminationResponse]:
    return service.list_examinations(
        session,
        search=search,
        exam_type=exam_type,
        academic_year=academic_year,
        semester=semester,
        status=status_filter,
        is_active=is_active,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/stats", response_model=ExaminationStatsResponse, summary="Get examination module statistics")
def get_examination_stats(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationStatsResponse:
    return service.get_stats(session)


@router.post("", response_model=ExaminationResponse, status_code=status.HTTP_201_CREATED, summary="Create examination")
def create_examination(
    payload: ExaminationCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationResponse:
    return service.create_examination(session, payload)


@router.get("/{exam_id}", response_model=ExaminationResponse, summary="Get examination details")
def get_examination(
    exam_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationResponse:
    return service.get_examination(session, exam_id)


@router.put("/{exam_id}", response_model=ExaminationResponse, summary="Update examination")
def update_examination(
    exam_id: uuid.UUID,
    payload: ExaminationUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationResponse:
    return service.update_examination(session, exam_id, payload)


@router.post("/{exam_id}/archive", response_model=ExaminationResponse, summary="Safely archive an examination")
def archive_examination(
    exam_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationResponse:
    return service.archive_examination(session, exam_id)


@router.delete("/{exam_id}", response_model=ExaminationDeleteResponse, summary="Delete examination without dependents")
def delete_examination(
    exam_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationDeleteResponse:
    return service.delete_examination(session, exam_id)


# --- Sessions ---


@router.get("/{exam_id}/sessions", response_model=list[ExaminationSessionResponse], summary="List sessions for examination")
def list_exam_sessions(
    exam_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
    is_active: bool | None = Query(default=None),
) -> list[ExaminationSessionResponse]:
    return service.list_sessions(session, exam_id, is_active=is_active)


@router.post(
    "/{exam_id}/sessions",
    response_model=ExaminationSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an examination session",
)
def create_exam_session(
    exam_id: uuid.UUID,
    payload: ExaminationSessionCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationSessionResponse:
    return service.create_session(session, exam_id, payload)


@sessions_router.put("/{session_id}", response_model=ExaminationSessionResponse, summary="Update an examination session")
def update_exam_session(
    session_id: uuid.UUID,
    payload: ExaminationSessionUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationSessionResponse:
    return service.update_session(session, session_id, payload)


@sessions_router.delete("/{session_id}", response_model=ExaminationSessionResponse, summary="Deactivate an examination session")
def deactivate_exam_session(
    session_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationSessionResponse:
    return service.deactivate_session(session, session_id)


# --- Subject Mappings ---


@router.get("/{exam_id}/subjects", response_model=list[ExaminationSubjectResponse], summary="List subjects mapped to examination")
def list_exam_subjects(
    exam_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
    is_active: bool | None = Query(default=None),
) -> list[ExaminationSubjectResponse]:
    return service.list_subject_mappings(session, exam_id, is_active=is_active)


@router.post(
    "/{exam_id}/subjects",
    response_model=ExaminationSubjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Map a reusable subject to an examination session",
)
def map_subject_to_examination(
    exam_id: uuid.UUID,
    payload: ExaminationSubjectCreate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationSubjectResponse:
    return service.map_subject_to_examination(session, exam_id, payload)


@mappings_router.put("/{mapping_id}", response_model=ExaminationSubjectResponse, summary="Update examination subject mapping")
def update_exam_subject_mapping(
    mapping_id: uuid.UUID,
    payload: ExaminationSubjectUpdate,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationSubjectResponse:
    return service.update_subject_mapping(session, mapping_id, payload)


@mappings_router.delete("/{mapping_id}", response_model=ExaminationSubjectDeleteResponse, summary="Safely remove subject mapping from examination")
def remove_exam_subject_mapping(
    mapping_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationService, Depends(get_examination_service)],
) -> ExaminationSubjectDeleteResponse:
    return service.remove_subject_mapping(session, mapping_id)
