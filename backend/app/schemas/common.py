"""Shared Pydantic response schemas."""

from typing import Any

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Structured error payload returned by centralized exception handlers."""

    code: str
    message: str
    details: dict[str, Any] | list[Any] | None = None
    request_id: str


class ErrorResponse(BaseModel):
    """Standardized API error response envelope."""

    error: ErrorDetail
