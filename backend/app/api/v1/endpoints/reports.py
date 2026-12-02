"""Official PDF and Excel Seating Report REST endpoints under /api/v1/reports."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.report import (
    GeneratedReportResponse,
    ReportFormat,
    ReportGenerateRequest,
    ReportType,
)
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Official Reports"])


def get_report_service(settings: Annotated[Settings, Depends(get_settings)]) -> ReportService:
    return ReportService(settings=settings)


@router.post(
    "/generate",
    response_model=GeneratedReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an official ReportLab PDF or OpenPyXL Excel report from a committed allocation",
)
def generate_report(
    payload: ReportGenerateRequest,
    request: Request,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ReportService, Depends(get_report_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR"))],
) -> GeneratedReportResponse:
    ip = request.client.host if request.client else None
    return service.generate_report(session, payload, actor=actor, ip_address=ip)


@router.get(
    "",
    response_model=PaginatedResponse[GeneratedReportResponse],
    summary="List generated report history scoped cleanly by role",
)
def list_reports(
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ReportService, Depends(get_report_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"))],
    allocation_id: uuid.UUID | None = Query(default=None),
    examination_id: uuid.UUID | None = Query(default=None),
    report_type: ReportType | None = Query(default=None),
    file_format: ReportFormat | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> PaginatedResponse[GeneratedReportResponse]:
    return service.list_reports(
        session,
        actor=actor,
        allocation_id=allocation_id,
        examination_id=examination_id,
        report_type=report_type,
        file_format=file_format,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{report_id}",
    response_model=GeneratedReportResponse,
    summary="Get metadata for a generated report",
)
def get_report(
    report_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ReportService, Depends(get_report_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"))],
) -> GeneratedReportResponse:
    report = service.get_report_or_404(session, report_id, actor=actor)
    return GeneratedReportResponse.model_validate(report)


@router.get(
    "/{report_id}/download",
    summary="Download generated PDF or Excel report binary",
)
def download_report(
    report_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[ReportService, Depends(get_report_service)],
    actor: Annotated[User, Depends(require_roles("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"))],
) -> Response:
    report, data = service.get_report_download_payload(session, report_id, actor=actor)
    media_type = (
        "application/pdf"
        if report.file_format == "pdf"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{report.file_name}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
