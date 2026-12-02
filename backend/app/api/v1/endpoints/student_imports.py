"""Guided Excel student import REST endpoints under /api/v1/student-imports."""

from typing import Annotated, Literal
import uuid

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import get_current_user, require_method_roles
from app.models.user import User
from app.services.audit_service import record_system_audit
from app.schemas.student_import import (
    ImportCommitRequest,
    ImportCommitResponse,
    ImportDetailResponse,
    ImportErrorsResponse,
    ImportPreviewRequest,
    ImportPreviewResponse,
    ImportUploadResponse,
    WorksheetsResponse,
)
from app.services.student_import_service import StudentImportService

router = APIRouter(
    prefix="/student-imports",
    tags=["Student Imports"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_student_import_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> StudentImportService:
    """Dependency returning StudentImportService."""
    return StudentImportService(settings=settings)


@router.post(
    "/upload",
    response_model=ImportUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload an Excel workbook (.xlsx / .xls) for student import",
)
async def upload_student_workbook(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentImportService, Depends(get_student_import_service)],
    file: UploadFile = File(...),
) -> ImportUploadResponse:
    content = await file.read()
    return service.upload_workbook(session, filename=file.filename, content=content)


@router.get(
    "/{import_id}/worksheets",
    response_model=WorksheetsResponse,
    summary="List worksheets and inspect headers / suggested mapping for a worksheet",
)
def get_import_worksheets(
    import_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentImportService, Depends(get_student_import_service)],
    worksheet: str | None = Query(default=None, description="Optional worksheet name to inspect columns."),
) -> WorksheetsResponse:
    return service.get_worksheets(session, import_id, worksheet_name=worksheet)


@router.post(
    "/{import_id}/preview",
    response_model=ImportPreviewResponse,
    summary="Validate mapped worksheet rows and return row-level preview",
)
def preview_student_import(
    import_id: uuid.UUID,
    payload: ImportPreviewRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentImportService, Depends(get_student_import_service)],
) -> ImportPreviewResponse:
    return service.preview_import(session, import_id, payload)


@router.post(
    "/{import_id}/commit",
    response_model=ImportCommitResponse,
    summary="Commit validated import rows using an explicit conflict policy",
)
def commit_student_import(
    import_id: uuid.UUID,
    payload: ImportCommitRequest,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentImportService, Depends(get_student_import_service)],
    actor: Annotated[User, Depends(get_current_user)],
) -> ImportCommitResponse:
    res = service.commit_import(session, import_id, payload)
    record_system_audit(
        session,
        actor=actor,
        action="STUDENT_IMPORT_COMMITTED",
        entity_type="student_import",
        entity_id=str(import_id),
        new_value=res.report.model_dump(mode="json"),
    )
    session.commit()
    return res


@router.get(
    "/{import_id}",
    response_model=ImportDetailResponse,
    summary="Get full import status, summary counts, and row results",
)
def get_student_import_detail(
    import_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentImportService, Depends(get_student_import_service)],
) -> ImportDetailResponse:
    return service.get_import_detail(session, import_id)


@router.get(
    "/{import_id}/errors",
    response_model=ImportErrorsResponse,
    summary="Get failed/invalid import rows as JSON or downloadable Excel (.xlsx)",
)
def get_student_import_errors(
    import_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[StudentImportService, Depends(get_student_import_service)],
    format: Literal["json", "xlsx"] = Query(default="json"),
) -> Response | ImportErrorsResponse:
    if format == "xlsx":
        filename, content = service.get_import_errors_excel(session, import_id)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    return service.get_import_errors_json(session, import_id)
