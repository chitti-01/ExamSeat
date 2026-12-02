"""Pydantic schemas for Block / Building master management."""

from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


class BlockBase(BaseModel):
    """Shared Block fields and normalization rules."""

    code: str = Field(..., min_length=1, max_length=32, description="Unique block code (e.g., BLK-A, MAIN).")
    name: str = Field(..., min_length=1, max_length=150, description="Official building/block name.")
    description: str | None = Field(default=None, max_length=2000)
    location: str | None = Field(default=None, max_length=200)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        cleaned = "".join(value.strip().upper().split())
        if not cleaned:
            raise ValueError("Block code cannot be blank.")
        return cleaned

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _clean_required(value)

    @field_validator("description", "location")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class BlockCreate(BlockBase):
    """Payload to create a Block."""


class BlockUpdate(BaseModel):
    """Payload to update an existing Block."""

    code: str | None = Field(default=None, min_length=1, max_length=32)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    location: str | None = Field(default=None, max_length=200)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = "".join(value.strip().upper().split())
        if not cleaned:
            raise ValueError("Block code cannot be blank.")
        return cleaned

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required(value)

    @field_validator("description", "location")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class BlockSummary(BaseModel):
    """Compact Block representation embedded in Room responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    is_active: bool


class BlockResponse(BlockSummary):
    """Full Block response including room counts."""

    description: str | None = None
    location: str | None = None
    room_count: int = 0
    active_room_count: int = 0
    created_at: datetime
    updated_at: datetime


class BlockStatsResponse(BaseModel):
    """Aggregated block statistics."""

    total_blocks: int
    active_blocks: int
    inactive_blocks: int
    total_rooms: int


class BlockDeleteResponse(BaseModel):
    """Confirmation payload returned when a block with zero rooms is deleted."""

    deleted_block_id: uuid.UUID
    code: str
    message: str
