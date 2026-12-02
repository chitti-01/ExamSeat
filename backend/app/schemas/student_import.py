"""Pydantic schemas for USN parsing and guided Excel student import workflow."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

ImportPolicy = Literal["insert_only", "update_existing", "skip_existing"]
ImportRowStatus = Literal[
    "valid_new",
    "valid_existing",
    "invalid",
    "duplicate_in_file",
    "inserted",
    "updated",
    "skipped",
    "failed",
]


class UsnParseResult(BaseModel):
    """Structured result of parsing a USN against configurable university patterns."""

    raw_usn: str
    normalized_usn: str
    matched_pattern: str | None = None
    branch_code: str | None = None
    admission_year: int | None = None
    student_serial: str | None = None
    branch_recognized: bool = False
    is_ambiguous: bool = False
    warnings: list[str] = Field(default_factory=list)


class ColumnMapping(BaseModel):
    """Maps target student fields to worksheet column headers."""

    usn: str | None = None
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None
    full_name: str | None = None
    branch: str | None = None
    admission_year: str | None = None
    current_academic_year: str | None = None
    semester: str | None = None
    section: str | None = None
    email: str | None = None
    phone: str | None = None


class RowOverride(BaseModel):
    """Manual per-row correction supplied during Excel import preview or commit."""

    row_number: int = Field(..., ge=1)
    usn: str | None = None
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None
    full_name: str | None = None
    branch_code: str | None = None
    admission_year: int | None = Field(default=None, ge=1990, le=2100)
    current_academic_year: int | None = Field(default=None, ge=1, le=10)
    semester: int | None = Field(default=None, ge=1, le=16)
    section: str | None = None
    email: str | None = None
    phone: str | None = None


class WorksheetInfo(BaseModel):
    """Metadata about an Excel worksheet."""

    name: str
    row_count: int
    column_count: int


class ImportUploadResponse(BaseModel):
    """Response returned after uploading an Excel workbook."""

    import_id: uuid.UUID
    original_filename: str
    file_size_bytes: int
    status: str
    worksheets: list[WorksheetInfo]
    created_at: datetime


class WorksheetsResponse(BaseModel):
    """Worksheet list plus optional header inspection and suggested mapping."""

    import_id: uuid.UUID
    original_filename: str
    worksheets: list[WorksheetInfo]
    selected_worksheet: str | None = None
    columns: list[str] = Field(default_factory=list)
    sample_rows: list[dict[str, Any]] = Field(default_factory=list)
    suggested_mapping: ColumnMapping | None = None


class ImportPreviewRequest(BaseModel):
    """Request to preview and validate worksheet rows under a column mapping."""

    worksheet_name: str = Field(..., min_length=1, max_length=255)
    column_mapping: ColumnMapping
    row_overrides: list[RowOverride] = Field(default_factory=list)


class ImportPreviewRowResponse(BaseModel):
    """Validated preview state for a single worksheet row."""

    model_config = ConfigDict(from_attributes=True)

    row_number: int
    normalized_usn: str | None
    status: str
    action_taken: str | None = None
    raw_data: dict[str, Any]
    normalized_data: dict[str, Any] | None = None
    validation_errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ImportPreviewSummary(BaseModel):
    """Summary counts shown during import preview."""

    total_rows: int
    valid_records: int
    invalid_records: int
    duplicate_usns: int
    existing_database_records: int
    missing_mandatory_fields: int
    unknown_branch_codes: int
    usn_parsing_warnings: int


class ImportPreviewResponse(BaseModel):
    """Preview result with summary counters and row-level validation diagnostics."""

    import_id: uuid.UUID
    selected_worksheet: str
    status: str
    column_mapping: ColumnMapping
    summary: ImportPreviewSummary
    rows: list[ImportPreviewRowResponse]


class ImportCommitRequest(BaseModel):
    """Request to commit a previewed import batch under an explicit conflict policy."""

    policy: ImportPolicy
    row_overrides: list[RowOverride] = Field(default_factory=list)


class ImportReportSummary(BaseModel):
    """Final counts produced after committing an import batch."""

    total_rows: int
    inserted_records: int
    updated_records: int
    skipped_records: int
    failed_records: int
    warnings: int


class ImportCommitResponse(BaseModel):
    """Final import report returned after commit."""

    import_id: uuid.UUID
    status: str
    policy: ImportPolicy
    committed_at: datetime
    report: ImportReportSummary
    rows: list[ImportPreviewRowResponse]


class ImportDetailResponse(BaseModel):
    """Full status and audit detail for an import batch."""

    import_id: uuid.UUID
    original_filename: str
    file_size_bytes: int
    selected_worksheet: str | None
    status: str
    policy: str | None
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    existing_rows: int
    inserted_count: int
    updated_count: int
    skipped_count: int
    failed_count: int
    warning_count: int
    summary_metadata: dict[str, Any] | None = None
    committed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    rows: list[ImportPreviewRowResponse]


class ImportErrorsResponse(BaseModel):
    """JSON representation of failed/invalid rows for an import batch."""

    import_id: uuid.UUID
    total_failed_or_invalid: int
    rows: list[ImportPreviewRowResponse]
