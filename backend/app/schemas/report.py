"""Pydantic schemas for official ReportLab PDF and OpenPyXL Excel seating reports."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict

ReportType = Literal[
    "room_seating_pdf",
    "student_slips_pdf",
    "invigilator_report_pdf",
    "master_report_pdf",
    "unallocated_report_pdf",
    "master_workbook_xlsx",
    "room_workbook_xlsx",
    "student_report_xlsx",
    "invigilator_workbook_xlsx",
]
ReportFormat = Literal["pdf", "xlsx"]
PaperOrientation = Literal["portrait", "landscape"]


class ReportGenerateRequest(BaseModel):
    """Request payload to generate a persisted official PDF or Excel seating report."""

    allocation_id: uuid.UUID
    report_type: ReportType
    orientation: PaperOrientation = "portrait"
    room_id: uuid.UUID | None = None
    student_id: uuid.UUID | None = None


class GeneratedReportResponse(BaseModel):
    """Metadata for a generated and persisted report artifact."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    allocation_id: uuid.UUID
    examination_id: uuid.UUID
    examination_session_id: uuid.UUID
    report_type: ReportType
    file_format: ReportFormat
    file_name: str
    file_size_bytes: int
    row_count: int
    room_id: uuid.UUID | None = None
    student_id: uuid.UUID | None = None
    orientation: PaperOrientation
    is_provisional: bool
    provisional_label: str | None = None
    allocation_version: int
    allocation_status: str
    institution_name: str
    status: str
    generated_by_user_id: uuid.UUID | None = None
    generated_by_username: str
    created_at: datetime
    updated_at: datetime
