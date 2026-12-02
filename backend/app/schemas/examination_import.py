"""Pydantic schemas for Examination Student Eligibility Excel import workflow."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.student_import import WorksheetInfo

EligibilityImportPolicy = Literal["insert_only", "skip_existing", "update_existing"]


class EligibilityColumnMapping(BaseModel):
    """Maps worksheet columns to eligibility validation fields."""

    usn: str | None = None
    student_name: str | None = None
    branch: str | None = None
    subject_code: str | None = None
    eligibility_status: str | None = None
    remarks: str | None = None


class EligibilityUploadResponse(BaseModel):
    import_id: uuid.UUID
    examination_id: uuid.UUID
    subject_id: uuid.UUID
    session_id: uuid.UUID
    elective_group_id: uuid.UUID | None = None
    original_filename: str
    file_size_bytes: int
    status: str
    worksheets: list[WorksheetInfo]
    created_at: datetime


class EligibilityWorksheetsResponse(BaseModel):
    import_id: uuid.UUID
    original_filename: str
    worksheets: list[WorksheetInfo]
    selected_worksheet: str | None = None
    columns: list[str] = Field(default_factory=list)
    sample_rows: list[dict[str, Any]] = Field(default_factory=list)
    suggested_mapping: EligibilityColumnMapping | None = None


class EligibilityPreviewRequest(BaseModel):
    worksheet_name: str = Field(..., min_length=1, max_length=255)
    column_mapping: EligibilityColumnMapping


class EligibilityImportRowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row_number: int
    normalized_usn: str | None = None
    status: str
    action_taken: str | None = None
    raw_data: dict[str, Any]
    normalized_data: dict[str, Any] | None = None
    validation_errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class EligibilityPreviewSummary(BaseModel):
    total_rows: int
    valid_rows: int
    invalid_rows: int
    existing_students: int
    unknown_usns: int
    duplicate_usns: int
    duplicate_eligibility_records: int
    branch_mismatches: int
    subject_mismatches: int
    missing_required_fields: int


class EligibilityPreviewResponse(BaseModel):
    import_id: uuid.UUID
    selected_worksheet: str
    status: str
    column_mapping: EligibilityColumnMapping
    summary: EligibilityPreviewSummary
    rows: list[EligibilityImportRowResponse]


class EligibilityCommitRequest(BaseModel):
    policy: EligibilityImportPolicy


class EligibilityImportReportSummary(BaseModel):
    total_rows: int
    inserted_records: int
    updated_records: int
    skipped_records: int
    failed_records: int
    warnings: int


class EligibilityCommitResponse(BaseModel):
    import_id: uuid.UUID
    status: str
    policy: EligibilityImportPolicy
    committed_at: datetime
    report: EligibilityImportReportSummary
    rows: list[EligibilityImportRowResponse]


class ExaminationImportSummaryResponse(BaseModel):
    import_id: uuid.UUID
    examination_id: uuid.UUID
    examination_code: str
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    session_id: uuid.UUID
    session_name: str
    elective_group_id: uuid.UUID | None = None
    original_filename: str
    file_size_bytes: int
    selected_worksheet: str | None = None
    status: str
    policy: str | None = None
    total_rows: int
    valid_rows: int
    invalid_rows: int
    unknown_usn_rows: int
    duplicate_usn_rows: int
    duplicate_eligibility_rows: int
    inserted_count: int
    updated_count: int
    skipped_count: int
    failed_count: int
    warning_count: int
    committed_at: datetime | None = None
    created_at: datetime


class ExaminationImportDetailResponse(ExaminationImportSummaryResponse):
    rows: list[EligibilityImportRowResponse]


class EligibilityImportErrorsResponse(BaseModel):
    import_id: uuid.UUID
    total_failed_or_invalid: int
    rows: list[EligibilityImportRowResponse]
