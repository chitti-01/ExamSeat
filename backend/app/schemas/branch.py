"""Pydantic schemas for Branch master management."""

from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_text(value: str) -> str:
    return " ".join(value.strip().split())


class BranchBase(BaseModel):
    """Shared Branch fields and normalization rules."""

    code: str = Field(..., min_length=1, max_length=32, description="Unique configurable branch code (e.g., 208, CS).")
    name: str = Field(..., min_length=1, max_length=150, description="Official academic branch name.")
    display_name: str = Field(..., min_length=1, max_length=100, description="Short display label for UI and reports.")
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Branch code cannot be blank.")
        return cleaned

    @field_validator("name", "display_name")
    @classmethod
    def normalize_label(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class BranchCreate(BranchBase):
    """Payload to create a new Branch."""


class BranchUpdate(BaseModel):
    """Payload to update an existing Branch."""

    code: str | None = Field(default=None, min_length=1, max_length=32)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Branch code cannot be blank.")
        return cleaned

    @field_validator("name", "display_name")
    @classmethod
    def normalize_label(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class BranchSummary(BaseModel):
    """Compact branch representation embedded in Student responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    display_name: str
    is_active: bool


class BranchResponse(BranchSummary):
    """Full Branch representation."""

    created_at: datetime
    updated_at: datetime
