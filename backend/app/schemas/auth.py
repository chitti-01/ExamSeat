"""Pydantic schemas for Authentication, RBAC Users, and System Audit Logs."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

UserRole = Literal["SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"]


def _validate_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
        raise ValueError("Password must be at least 8 characters and include at least one letter and one number.")
    return value


def _clean_username(value: str) -> str:
    cleaned = value.strip().lower()
    if len(cleaned) < 3 or any(ch.isspace() for ch in cleaned):
        raise ValueError("Username must be at least 3 characters with no spaces.")
    return cleaned


def _clean_full_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Full name is required.")
    return cleaned


def _clean_email(value: str) -> str:
    cleaned = value.strip().lower()
    if any(ch.isspace() for ch in cleaned) or cleaned.count("@") != 1:
        raise ValueError("Valid email address is required.")
    local, domain = cleaned.split("@", 1)
    if not local or "." not in domain or any(not part for part in domain.split(".")):
        raise ValueError("Valid email address is required.")
    return cleaned


class BootstrapStatusResponse(BaseModel):
    """Indicates whether initial SUPER_ADMIN setup is still required."""

    needs_bootstrap: bool
    user_count: int


class BootstrapAdminRequest(BaseModel):
    """Initial first-time SUPER_ADMIN provisioning payload."""

    username: str = Field(min_length=3, max_length=64)
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        return _clean_username(v)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str) -> str:
        return _clean_full_name(v)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        return _clean_email(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return _validate_password_strength(v)


class LoginRequest(BaseModel):
    """Username/email + password login credentials."""

    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserSummaryResponse(BaseModel):
    """Safe user profile without exposing password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    assigned_room_ids: list[str] = Field(default_factory=list)
    last_login_at: datetime | None = None
    deactivated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class TokenResponse(BaseModel):
    """Authenticated JWT session response."""

    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: UserSummaryResponse


class UserCreateRequest(BaseModel):
    """Admin request to create a role-scoped system account."""

    username: str = Field(min_length=3, max_length=64)
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    assigned_room_ids: list[uuid.UUID] = Field(default_factory=list)
    is_active: bool = True

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        return _clean_username(v)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str) -> str:
        return _clean_full_name(v)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str) -> str:
        return _clean_email(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return _validate_password_strength(v)


class UserUpdateRequest(BaseModel):
    """Update user profile, role, optional room assignments, or reset password."""

    email: str | None = Field(default=None, min_length=5, max_length=255)
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    role: UserRole | None = None
    assigned_room_ids: list[uuid.UUID] | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    reason: str | None = Field(default=None, max_length=500)

    @field_validator("email")
    @classmethod
    def clean_email(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _clean_email(v)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _clean_full_name(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_password_strength(v)


class UserStatusActionRequest(BaseModel):
    """Reasoned activation/deactivation request."""

    reason: str | None = Field(default=None, max_length=500)


class SystemAuditLogResponse(BaseModel):
    """Serialized immutable SystemAuditLog record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    actor_username: str
    actor_role: str | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    old_value: dict[str, Any] | None = None
    new_value: dict[str, Any] | None = None
    reason: str | None = None
    ip_address: str | None = None
    created_at: datetime
