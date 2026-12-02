"""Pydantic schemas for Examinations, Sessions, Subjects, Mappings, Elective Groups, and Eligibility."""

from datetime import date, datetime, time
from decimal import Decimal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.branch import BranchSummary


def _clean_required(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        raise ValueError("Field cannot be blank.")
    return cleaned


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    return cleaned or None


def _normalize_code(value: str) -> str:
    cleaned = "".join(value.strip().upper().split())
    if not cleaned:
        raise ValueError("Code cannot be blank.")
    return cleaned


# --- Examinations ---


class ExaminationCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    exam_type: str = Field(..., min_length=1, max_length=64)
    academic_year: str = Field(..., min_length=1, max_length=32)
    semester: int | None = Field(default=None, ge=1, le=16)
    start_date: date
    end_date: date
    description: str | None = Field(default=None, max_length=2000)
    status: str = Field(default="draft", min_length=1, max_length=32)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def norm_code(cls, v: str) -> str:
        return _normalize_code(v)

    @field_validator("name", "academic_year")
    @classmethod
    def clean_req(cls, v: str) -> str:
        return _clean_required(v)

    @field_validator("exam_type", "status")
    @classmethod
    def norm_lower(cls, v: str) -> str:
        return _clean_required(v).lower().replace(" ", "_")

    @field_validator("description")
    @classmethod
    def clean_desc(cls, v: str | None) -> str | None:
        return _clean_optional(v)

    @model_validator(mode="after")
    def validate_dates(self) -> "ExaminationCreate":
        if self.end_date < self.start_date:
            raise ValueError("Examination end_date cannot be earlier than start_date.")
        return self


class ExaminationUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    exam_type: str | None = Field(default=None, min_length=1, max_length=64)
    academic_year: str | None = Field(default=None, min_length=1, max_length=32)
    semester: int | None = Field(default=None, ge=1, le=16)
    start_date: date | None = None
    end_date: date | None = None
    description: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, min_length=1, max_length=32)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def norm_code(cls, v: str | None) -> str | None:
        return _normalize_code(v) if v is not None else None

    @field_validator("name", "academic_year")
    @classmethod
    def clean_req(cls, v: str | None) -> str | None:
        return _clean_required(v) if v is not None else None

    @field_validator("exam_type", "status")
    @classmethod
    def norm_lower(cls, v: str | None) -> str | None:
        return _clean_required(v).lower().replace(" ", "_") if v is not None else None

    @field_validator("description")
    @classmethod
    def clean_desc(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class ExaminationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    exam_type: str
    academic_year: str
    status: str
    is_active: bool


class ExaminationResponse(ExaminationSummary):
    semester: int | None = None
    start_date: date
    end_date: date
    description: str | None = None
    archived_at: datetime | None = None
    session_count: int = 0
    subject_count: int = 0
    eligible_student_count: int = 0
    created_at: datetime
    updated_at: datetime


class ExaminationStatsResponse(BaseModel):
    total_examinations: int
    upcoming_examinations: int
    active_examinations: int
    archived_examinations: int
    active_sessions: int
    total_subjects: int
    eligible_student_count: int
    pending_imports: int
    failed_imports: int


class ExaminationDeleteResponse(BaseModel):
    deleted_examination_id: uuid.UUID
    code: str
    message: str


# --- Examination Sessions ---


class ExaminationSessionCreate(BaseModel):
    exam_date: date
    session_name: str = Field(..., min_length=1, max_length=100)
    session_type: str = Field(..., min_length=1, max_length=32)
    start_time: time
    end_time: time
    reporting_time: time | None = None
    status: str = Field(default="scheduled", min_length=1, max_length=32)
    is_active: bool = True
    instructions: str | None = Field(default=None, max_length=2000)

    @field_validator("session_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return _clean_required(v)

    @field_validator("session_type")
    @classmethod
    def norm_type(cls, v: str) -> str:
        return _normalize_code(v)

    @field_validator("status")
    @classmethod
    def norm_status(cls, v: str) -> str:
        return _clean_required(v).lower()

    @field_validator("instructions")
    @classmethod
    def clean_instr(cls, v: str | None) -> str | None:
        return _clean_optional(v)

    @model_validator(mode="after")
    def validate_times(self) -> "ExaminationSessionCreate":
        if self.end_time <= self.start_time:
            raise ValueError("Session end_time must be later than start_time.")
        if self.reporting_time is not None and self.reporting_time > self.start_time:
            raise ValueError("Session reporting_time cannot be later than start_time.")
        return self


class ExaminationSessionUpdate(BaseModel):
    exam_date: date | None = None
    session_name: str | None = Field(default=None, min_length=1, max_length=100)
    session_type: str | None = Field(default=None, min_length=1, max_length=32)
    start_time: time | None = None
    end_time: time | None = None
    reporting_time: time | None = None
    status: str | None = Field(default=None, min_length=1, max_length=32)
    is_active: bool | None = None
    instructions: str | None = Field(default=None, max_length=2000)

    @field_validator("session_name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        return _clean_required(v) if v is not None else None

    @field_validator("session_type")
    @classmethod
    def norm_type(cls, v: str | None) -> str | None:
        return _normalize_code(v) if v is not None else None

    @field_validator("status")
    @classmethod
    def norm_status(cls, v: str | None) -> str | None:
        return _clean_required(v).lower() if v is not None else None

    @field_validator("instructions")
    @classmethod
    def clean_instr(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class ExaminationSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    examination_id: uuid.UUID
    exam_date: date
    session_name: str
    session_type: str
    start_time: time
    end_time: time
    reporting_time: time | None = None
    status: str
    is_active: bool
    instructions: str | None = None
    subject_count: int = 0
    created_at: datetime
    updated_at: datetime


# --- Subjects ---


class SubjectCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    branch_id: uuid.UUID | None = None
    semester: int | None = Field(default=None, ge=1, le=16)
    category: str = Field(default="regular", min_length=1, max_length=32)
    credits: Decimal | None = Field(default=None, ge=0, le=30)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def norm_code(cls, v: str) -> str:
        return _normalize_code(v)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return _clean_required(v)

    @field_validator("category")
    @classmethod
    def norm_cat(cls, v: str) -> str:
        return _clean_required(v).lower().replace(" ", "_")


class SubjectUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    branch_id: uuid.UUID | None = None
    semester: int | None = Field(default=None, ge=1, le=16)
    category: str | None = Field(default=None, min_length=1, max_length=32)
    credits: Decimal | None = Field(default=None, ge=0, le=30)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def norm_code(cls, v: str | None) -> str | None:
        return _normalize_code(v) if v is not None else None

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        return _clean_required(v) if v is not None else None

    @field_validator("category")
    @classmethod
    def norm_cat(cls, v: str | None) -> str | None:
        return _clean_required(v).lower().replace(" ", "_") if v is not None else None


class SubjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    category: str
    semester: int | None = None
    is_active: bool


class SubjectResponse(SubjectSummary):
    branch_id: uuid.UUID | None = None
    branch: BranchSummary | None = None
    credits: Decimal | None = None
    deactivated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


# --- Examination Subject Mapping ---


class ExaminationSubjectCreate(BaseModel):
    subject_id: uuid.UUID
    session_id: uuid.UUID
    question_paper_code: str | None = Field(default=None, max_length=64)
    subject_notes: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("question_paper_code", "subject_notes")
    @classmethod
    def clean_opt(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class ExaminationSubjectUpdate(BaseModel):
    session_id: uuid.UUID | None = None
    question_paper_code: str | None = Field(default=None, max_length=64)
    subject_notes: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("question_paper_code", "subject_notes")
    @classmethod
    def clean_opt(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class ExaminationSubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    examination_id: uuid.UUID
    subject_id: uuid.UUID
    session_id: uuid.UUID
    subject: SubjectResponse
    session: ExaminationSessionResponse
    question_paper_code: str | None = None
    subject_notes: str | None = None
    is_active: bool
    eligible_student_count: int = 0
    created_at: datetime
    updated_at: datetime


class ExaminationSubjectDeleteResponse(BaseModel):
    deleted_mapping_id: uuid.UUID
    message: str


# --- Elective Groups ---


class BranchCountItem(BaseModel):
    branch_code: str
    branch_name: str
    student_count: int


class ElectiveGroupCreate(BaseModel):
    examination_id: uuid.UUID
    examination_subject_id: uuid.UUID
    group_code: str = Field(..., min_length=1, max_length=64)
    group_name: str = Field(..., min_length=1, max_length=200)
    grouping_policy: str = Field(default="same_room_preferred", min_length=1, max_length=32)
    overflow_policy: str = Field(default="report_conflict", min_length=1, max_length=32)
    notes: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("group_code")
    @classmethod
    def norm_code(cls, v: str) -> str:
        return _normalize_code(v)

    @field_validator("group_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return _clean_required(v)

    @field_validator("grouping_policy", "overflow_policy")
    @classmethod
    def norm_policy(cls, v: str) -> str:
        return _clean_required(v).lower().replace(" ", "_")

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class ElectiveGroupUpdate(BaseModel):
    group_code: str | None = Field(default=None, min_length=1, max_length=64)
    group_name: str | None = Field(default=None, min_length=1, max_length=200)
    grouping_policy: str | None = Field(default=None, min_length=1, max_length=32)
    overflow_policy: str | None = Field(default=None, min_length=1, max_length=32)
    notes: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("group_code")
    @classmethod
    def norm_code(cls, v: str | None) -> str | None:
        return _normalize_code(v) if v is not None else None

    @field_validator("group_name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        return _clean_required(v) if v is not None else None

    @field_validator("grouping_policy", "overflow_policy")
    @classmethod
    def norm_policy(cls, v: str | None) -> str | None:
        return _clean_required(v).lower().replace(" ", "_") if v is not None else None

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class ElectiveGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    examination_id: uuid.UUID
    examination_subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    group_code: str
    group_name: str
    grouping_policy: str
    overflow_policy: str
    notes: str | None = None
    is_active: bool
    student_count: int = 0
    branch_breakdown: list[BranchCountItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# --- Student Eligibility ---


class StudentEligibilityCreate(BaseModel):
    student_id: uuid.UUID
    examination_id: uuid.UUID
    subject_id: uuid.UUID
    session_id: uuid.UUID | None = None
    elective_group_id: uuid.UUID | None = None
    eligibility_status: str = Field(default="eligible", min_length=1, max_length=32)
    remarks: str | None = Field(default=None, max_length=1000)
    is_active: bool = True

    @field_validator("eligibility_status")
    @classmethod
    def norm_status(cls, v: str) -> str:
        return _clean_required(v).lower().replace(" ", "_")

    @field_validator("remarks")
    @classmethod
    def clean_remarks(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class StudentEligibilityUpdate(BaseModel):
    eligibility_status: str | None = Field(default=None, min_length=1, max_length=32)
    validation_status: str | None = Field(default=None, min_length=1, max_length=32)
    elective_group_id: uuid.UUID | None = None
    remarks: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None

    @field_validator("eligibility_status", "validation_status")
    @classmethod
    def norm_status(cls, v: str | None) -> str | None:
        return _clean_required(v).lower().replace(" ", "_") if v is not None else None

    @field_validator("remarks")
    @classmethod
    def clean_remarks(cls, v: str | None) -> str | None:
        return _clean_optional(v)


class StudentEligibilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    student_usn: str
    student_name: str
    student_branch_code: str
    student_branch_name: str
    examination_id: uuid.UUID
    examination_code: str
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    subject_category: str
    examination_subject_id: uuid.UUID
    session_id: uuid.UUID
    session_name: str
    exam_date: date
    elective_group_id: uuid.UUID | None = None
    elective_group_code: str | None = None
    eligibility_status: str
    validation_status: str
    import_source: str
    import_id: uuid.UUID | None = None
    remarks: str | None = None
    is_active: bool
    registered_at: datetime
    created_at: datetime
    updated_at: datetime
