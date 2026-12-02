"""Guided Excel Examination Eligibility Import REST endpoints under /api/v1/examination-imports."""

from typing import Annotated, Literal
import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_method_roles
from app.models.user import User
from app.services.audit_service import record_system_audit
from app.schemas.common import PaginatedResponse
from app.schemas.examination_import import (
    EligibilityCommitRequest,
    EligibilityCommitResponse,
    EligibilityImportErrorsResponse,
    EligibilityPreviewRequest,
    EligibilityPreviewResponse,
    EligibilityUploadResponse,
    EligibilityWorksheetsResponse,
    ExaminationImportDetailResponse,
    ExaminationImportSummaryResponse,
)
from app.services.examination_import_service import ExaminationImportService

router = APIRouter(
    prefix="/examination-imports",
    tags=["Examination Imports"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_examination_import_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ExaminationImportService:
    return ExaminationImportService(settings=settings)


@router.get(
    "",
    response_model=PaginatedResponse[ExaminationImportSummaryResponse],
    summary="List examination eligibility import history",
)
def list_examination_imports(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
    examination_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> PaginatedResponse[ExaminationImportSummaryResponse]:
    return service.list_imports(
        session,
        examination_id=examination_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/upload",
    response_model=EligibilityUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload an Excel roster for an examination subject & session",
)
async def upload_eligibility_workbook(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
    examination_id: uuid.UUID = Form(...),
    subject_id: uuid.UUID = Form(...),
    session_id: uuid.UUID | None = Form(default=None),
    elective_group_id: uuid.UUID | None = Form(default=None),
    file: UploadFile = File(...),
) -> EligibilityUploadResponse:
    content = await file.read()
    return service.upload_workbook(
        session,
        examination_id=examination_id,
        subject_id=subject_id,
        session_id=session_id,
        elective_group_id=elective_group_id,
        filename=file.filename,
        content=content,
    )


@router.get(
    "/{import_id}/worksheets",
    response_model=EligibilityWorksheetsResponse,
    summary="List worksheets and inspect headers / suggested mapping",
)
def get_eligibility_worksheets(
    import_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
    worksheet: str | None = Query(default=None),
) -> EligibilityWorksheetsResponse:
    return service.get_worksheets(session, import_id, worksheet_name=worksheet)


@router.post(
    "/{import_id}/preview",
    response_model=EligibilityPreviewResponse,
    summary="Validate mapped worksheet rows against Student master registry",
)
def preview_eligibility_import(
    import_id: uuid.UUID,
    payload: EligibilityPreviewRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
) -> EligibilityPreviewResponse:
    return service.preview_import(session, import_id, payload)


@router.post(
    "/{import_id}/commit",
    response_model=EligibilityCommitResponse,
    summary="Commit validated eligibility rows using an explicit conflict policy",
)
def commit_eligibility_import(
    import_id: uuid.UUID,
    payload: EligibilityCommitRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
    actor: Annotated[User, Depends(get_current_user)],
) -> EligibilityCommitResponse:
    res = service.commit_import(session, import_id, payload)
    record_system_audit(
        session,
        actor=actor,
        action="ELIGIBILITY_IMPORT_COMMITTED",
        entity_type="examination_import",
        entity_id=str(import_id),
        new_value=res.report.model_dump(mode="json"),
    )
    session.commit()
    return res


@router.get(
    "/{import_id}",
    response_model=ExaminationImportDetailResponse,
    summary="Get full eligibility import detail and row diagnostics",
)
def get_eligibility_import_detail(
    import_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
) -> ExaminationImportDetailResponse:
    return service.get_import_detail(session, import_id)


@router.get(
    "/{import_id}/errors",
    response_model=EligibilityImportErrorsResponse,
    summary="Get failed/rejected eligibility rows as JSON or downloadable Excel (.xlsx)",
)
def get_eligibility_import_errors(
    import_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ExaminationImportService, Depends(get_examination_import_service)],
    format: Literal["json", "xlsx"] = Query(default="json"),
) -> Response | EligibilityImportErrorsResponse:
    if format == "xlsx":
        filename, content = service.get_import_errors_excel(session, import_id)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    return service.get_import_errors_json(session, import_id)
