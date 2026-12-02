"""Shared Pydantic response schemas."""

from math import ceil
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ErrorDetail(BaseModel):
    """Structured error payload returned by centralized exception handlers."""

    code: str
    message: str
    details: dict[str, Any] | list[Any] | None = None
    request_id: str


class ErrorResponse(BaseModel):
    """Standardized API error response envelope."""

    error: ErrorDetail


class PaginatedResponse(BaseModel, Generic[T]):
    """Standardized paginated list response envelope."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def create(cls, items: list[T], total: int, page: int, page_size: int) -> "PaginatedResponse[T]":
        total_pages = ceil(total / page_size) if total > 0 else 1
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )
