"""Report generation orchestration, persistence, authorization, and secure download service."""

from pathlib import Path
import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, ResourceNotFoundError
from app.models.generated_report import GeneratedReport
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.report import GeneratedReportResponse, ReportGenerateRequest
from app.services.allocation.allocation_orchestrator import AllocationOrchestrator
from app.services.audit_service import record_system_audit
from app.services.excel.seating_report_exporter import (
    build_invigilator_workbook_xlsx,
    build_master_workbook_xlsx,
    build_room_workbook_xlsx,
    build_student_report_xlsx,
)
from app.services.pdf.report_generator import (
    build_invigilator_report_pdf,
    build_master_report_pdf,
    build_room_seating_pdf,
    build_student_slips_pdf,
    build_unallocated_report_pdf,
)

INVIGILATOR_ALLOWED_REPORT_TYPES = {
    "room_seating_pdf",
    "invigilator_report_pdf",
    "invigilator_workbook_xlsx",
}


class ReportService:
    """Coordinates PDF/Excel report generation from committed allocations with RBAC & audit logging."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._orchestrator = AllocationOrchestrator()

    def _storage_root(self) -> Path:
        root = Path(self._settings.reports_storage_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _safe_slug(self, text: str) -> str:
        return re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_") or "report"

    def generate_report(
        self,
        db: Session,
        payload: ReportGenerateRequest,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> GeneratedReportResponse:
        # INVIGILATOR can only generate room/invigilator reports for their assigned rooms
        allowed_rooms: set[uuid.UUID] | None = None
        if actor.role == "INVIGILATOR":
            if payload.report_type not in INVIGILATOR_ALLOWED_REPORT_TYPES:
                raise ForbiddenError(
                    f"Invigilators may only generate room or invigilator attendance reports, not '{payload.report_type}'.",
                    details={"report_type": payload.report_type},
                )
            allowed_rooms = {uuid.UUID(str(rid)) for rid in (actor.assigned_room_ids or [])}
            if not allowed_rooms:
                raise ForbiddenError("No examination rooms are assigned to your invigilator account.")
            if payload.room_id is not None and payload.room_id not in allowed_rooms:
                raise ForbiddenError("You are not assigned to the requested room.")

        alloc = self._orchestrator.get_allocation(db, payload.allocation_id)
        if alloc.status in ("DRAFT", "FAILED"):
            raise ConflictError(
                f"Official reports cannot be generated from '{alloc.status}' or uncommitted preview data. Commit first.",
                details={"allocation_id": str(alloc.id), "status": alloc.status},
            )

        rooms = self._orchestrator.get_allocation_rooms(
            db,
            alloc.id,
            include_empty_rooms=False,
            allowed_room_ids=allowed_rooms,
        )
        if payload.room_id is not None:
            rooms = [r for r in rooms if r.room_id == payload.room_id]
            if not rooms:
                raise ResourceNotFoundError(
                    f"Room '{payload.room_id}' has no seats or is not part of this allocation scope.",
                    details={"room_id": str(payload.room_id)},
                )

        institution_name = self._settings.institution_name
        file_format = "pdf" if payload.report_type.endswith("_pdf") else "xlsx"

        if payload.report_type == "room_seating_pdf":
            content_bytes, row_count = build_room_seating_pdf(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
                orientation=payload.orientation,
            )
        elif payload.report_type == "student_slips_pdf":
            content_bytes, row_count = build_student_slips_pdf(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
                student_id_filter=str(payload.student_id) if payload.student_id else None,
                orientation=payload.orientation,
            )
        elif payload.report_type == "invigilator_report_pdf":
            content_bytes, row_count = build_invigilator_report_pdf(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
                orientation=payload.orientation,
            )
        elif payload.report_type == "master_report_pdf":
            content_bytes, row_count = build_master_report_pdf(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
                conflicts=alloc.conflicts,
                orientation=payload.orientation,
            )
        elif payload.report_type == "unallocated_report_pdf":
            unallocated = self._orchestrator.get_unallocated_students(db, alloc.id)
            content_bytes, row_count = build_unallocated_report_pdf(
                institution_name=institution_name,
                allocation=alloc,
                unallocated=unallocated,
                conflicts=alloc.conflicts,
                orientation=payload.orientation,
            )
        elif payload.report_type == "master_workbook_xlsx":
            unallocated = self._orchestrator.get_unallocated_students(db, alloc.id)
            content_bytes, row_count = build_master_workbook_xlsx(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
                unallocated=unallocated,
                conflicts=alloc.conflicts,
            )
        elif payload.report_type == "room_workbook_xlsx":
            content_bytes, row_count = build_room_workbook_xlsx(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
            )
        elif payload.report_type == "student_report_xlsx":
            content_bytes, row_count = build_student_report_xlsx(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
            )
        elif payload.report_type == "invigilator_workbook_xlsx":
            content_bytes, row_count = build_invigilator_workbook_xlsx(
                institution_name=institution_name,
                allocation=alloc,
                rooms=rooms,
            )
        else:
            raise BadRequestError(f"Unsupported report type '{payload.report_type}'.")

        report_id = uuid.uuid4()
        exam_slug = self._safe_slug(alloc.examination_code)
        type_slug = self._safe_slug(payload.report_type)
        provisional_tag = "_PROVISIONAL" if alloc.is_provisional else ""
        friendly_name = f"{exam_slug}_v{alloc.version_number}_{type_slug}{provisional_tag}.{file_format}"

        storage_root = self._storage_root()
        target_path = (storage_root / f"{report_id}.{file_format}").resolve()
        if not target_path.is_relative_to(storage_root):
            raise BadRequestError("Invalid storage target path resolved.")
        target_path.write_bytes(content_bytes)

        record = GeneratedReport(
            id=report_id,
            allocation_id=alloc.id,
            examination_id=alloc.examination_id,
            examination_session_id=alloc.examination_session_id,
            report_type=payload.report_type,
            file_format=file_format,
            file_name=friendly_name,
            stored_file_path=str(target_path),
            file_size_bytes=len(content_bytes),
            row_count=row_count,
            room_id=payload.room_id,
            student_id=payload.student_id,
            orientation=payload.orientation,
            is_provisional=alloc.is_provisional,
            provisional_label=alloc.provisional_label,
            allocation_version=alloc.version_number,
            allocation_status=alloc.status,
            institution_name=institution_name,
            status="completed",
            generated_by_user_id=actor.id,
            generated_by_username=actor.username,
        )
        db.add(record)
        db.flush()

        record_system_audit(
            db,
            actor=actor,
            action="REPORT_GENERATED",
            entity_type="generated_report",
            entity_id=str(record.id),
            new_value={
                "report_type": record.report_type,
                "file_format": record.file_format,
                "allocation_id": str(alloc.id),
                "allocation_version": alloc.version_number,
                "row_count": record.row_count,
                "is_provisional": record.is_provisional,
            },
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(record)
        return GeneratedReportResponse.model_validate(record)

    def list_reports(
        self,
        db: Session,
        *,
        actor: User,
        allocation_id: uuid.UUID | None = None,
        examination_id: uuid.UUID | None = None,
        report_type: str | None = None,
        file_format: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[GeneratedReportResponse]:
        stmt = select(GeneratedReport)
        count_stmt = select(func.count(GeneratedReport.id))

        if actor.role == "INVIGILATOR":
            stmt = stmt.where(GeneratedReport.report_type.in_(INVIGILATOR_ALLOWED_REPORT_TYPES))
            count_stmt = count_stmt.where(GeneratedReport.report_type.in_(INVIGILATOR_ALLOWED_REPORT_TYPES))

        if allocation_id is not None:
            stmt = stmt.where(GeneratedReport.allocation_id == allocation_id)
            count_stmt = count_stmt.where(GeneratedReport.allocation_id == allocation_id)
        if examination_id is not None:
            stmt = stmt.where(GeneratedReport.examination_id == examination_id)
            count_stmt = count_stmt.where(GeneratedReport.examination_id == examination_id)
        if report_type:
            stmt = stmt.where(GeneratedReport.report_type == report_type)
            count_stmt = count_stmt.where(GeneratedReport.report_type == report_type)
        if file_format:
            stmt = stmt.where(GeneratedReport.file_format == file_format)
            count_stmt = count_stmt.where(GeneratedReport.file_format == file_format)

        total = int(db.execute(count_stmt).scalar_one())
        items = list(
            db.execute(
                stmt.order_by(GeneratedReport.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        total_pages = max(1, (total + page_size - 1) // page_size)
        return PaginatedResponse[GeneratedReportResponse](
            items=[GeneratedReportResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_report_or_404(self, db: Session, report_id: uuid.UUID, *, actor: User) -> GeneratedReport:
        report = db.execute(select(GeneratedReport).where(GeneratedReport.id == report_id)).scalar_one_or_none()
        if report is None:
            raise ResourceNotFoundError(f"Generated report '{report_id}' was not found.", details={"report_id": str(report_id)})
        if actor.role == "INVIGILATOR":
            if report.report_type not in INVIGILATOR_ALLOWED_REPORT_TYPES:
                raise ForbiddenError("Invigilators cannot access master/student/unallocated reports.")
            assigned = {uuid.UUID(str(rid)) for rid in (actor.assigned_room_ids or [])}
            if report.room_id is None or report.room_id not in assigned:
                raise ForbiddenError("Invigilators may only access single-room reports for their assigned rooms.")
        return report

    def get_report_download_payload(
        self,
        db: Session,
        report_id: uuid.UUID,
        *,
        actor: User,
    ) -> tuple[GeneratedReport, bytes]:
        report = self.get_report_or_404(db, report_id, actor=actor)
        storage_root = self._storage_root()
        target = Path(report.stored_file_path).resolve()
        if not target.is_relative_to(storage_root):
            raise ForbiddenError("Invalid report artifact path detected.")
        if not target.exists():
            raise ResourceNotFoundError("Report artifact file is missing from storage.")
        return report, target.read_bytes()
