"""Pydantic schemas for Student master CRUD, filtering, and statistics."""

from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.branch import BranchSummary
from app.schemas.common import PaginatedResponse


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    return cleaned or None


def _clean_required_text(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        raise ValueError("Field cannot be blank.")
    return cleaned


class StudentBase(BaseModel):
    """Shared validated fields for Student creation and updates."""

    usn: str = Field(..., min_length=2, max_length=64)
    first_name: str = Field(..., min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    full_name: str | None = Field(default=None, max_length=255)
    branch_id: uuid.UUID
    admission_year: int = Field(..., ge=1990, le=2100)
    current_academic_year: int | None = Field(default=None, ge=1, le=10)
    semester: int | None = Field(default=None, ge=1, le=16)
    section: str | None = Field(default=None, max_length=16)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    is_active: bool = True

    @field_validator("usn")
    @classmethod
    def normalize_usn(cls, value: str) -> str:
        cleaned = "".join(value.strip().upper().split())
        if len(cleaned) < 2:
            raise ValueError("USN must contain at least 2 non-whitespace characters.")
        return cleaned

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_required_name(cls, value: str) -> str:
        return _clean_required_text(value)

    @field_validator("middle_name", "full_name", "section", "email", "phone")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("section")
    @classmethod
    def uppercase_section(cls, value: str | None) -> str | None:
        return value.upper() if value is not None else None

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str | None) -> str | None:
        if value is not None and "@" not in value:
            raise ValueError("Email must contain '@'.")
        return value.lower() if value is not None else None

    @model_validator(mode="after")
    def derive_full_name(self) -> "StudentBase":
        if not self.full_name:
            parts = [self.first_name, self.middle_name, self.last_name]
            self.full_name = " ".join(part for part in parts if part)
        return self


class StudentCreate(StudentBase):
    """Payload to create a Student record."""


class StudentUpdate(BaseModel):
    """Payload to update an existing Student record."""

    usn: str | None = Field(default=None, min_length=2, max_length=64)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    full_name: str | None = Field(default=None, max_length=255)
    branch_id: uuid.UUID | None = None
    admission_year: int | None = Field(default=None, ge=1990, le=2100)
    current_academic_year: int | None = Field(default=None, ge=1, le=10)
    semester: int | None = Field(default=None, ge=1, le=16)
    section: str | None = Field(default=None, max_length=16)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None

    @field_validator("usn")
    @classmethod
    def normalize_usn(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = "".join(value.strip().upper().split())
        if len(cleaned) < 2:
            raise ValueError("USN must contain at least 2 non-whitespace characters.")
        return cleaned

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value)

    @field_validator("middle_name", "full_name", "section", "email", "phone")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @field_validator("section")
    @classmethod
    def uppercase_section(cls, value: str | None) -> str | None:
        return value.upper() if value is not None else None

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str | None) -> str | None:
        if value is not None and "@" not in value:
            raise ValueError("Email must contain '@'.")
        return value.lower() if value is not None else None


class StudentResponse(BaseModel):
    """Student master response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    usn: str
    first_name: str
    middle_name: str | None
    last_name: str
    full_name: str
    branch_id: uuid.UUID
    branch: BranchSummary
    admission_year: int
    current_academic_year: int | None
    semester: int | None
    section: str | None
    email: str | None
    phone: str | None
    is_active: bool
    deactivated_at: datetime | None
    created_at: datetime
    updated_at: datetime
    usn_warnings: list[str] = Field(default_factory=list)


class StudentStatsResponse(BaseModel):
    """Aggregated student master statistics."""

    total_students: int
    active_students: int
    inactive_students: int
    active_branches: int
    admission_years: list[int]


class StudentListResponse(PaginatedResponse[StudentResponse]):
    """Paginated student list response."""
