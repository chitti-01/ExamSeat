"""Centralized application exceptions and FastAPI exception handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_ctx

logger = logging.getLogger("examseat.exceptions")

_SENSITIVE_VALIDATION_FIELDS = frozenset(
    {"password", "new_password", "current_password", "secret", "token", "api_key"}
)


def _format_validation_errors(raw_errors: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]], dict[str, str]]:
    """Build sanitized, field-level validation details without leaking secret inputs."""
    sanitized_errors: list[dict[str, Any]] = []
    field_errors: dict[str, str] = {}
    summary_parts: list[str] = []

    for err in raw_errors:
        loc_parts = [str(part) for part in err.get("loc", ()) if part not in {"body", "query", "path"}]
        field_key = ".".join(loc_parts) if loc_parts else "request"
        raw_msg = str(err.get("msg") or "Invalid value.")
        clean_msg = raw_msg.removeprefix("Value error, ").strip() or "Invalid value."

        item = {key: val for key, val in err.items() if key != "input"}
        is_sensitive = any(part.lower() in _SENSITIVE_VALIDATION_FIELDS for part in loc_parts)
        if is_sensitive:
            item["input"] = "[REDACTED]"
        elif "input" in err:
            item["input"] = err["input"]

        item["field"] = field_key
        item["msg"] = clean_msg
        sanitized_errors.append(item)

        if field_key not in field_errors:
            field_errors[field_key] = clean_msg
            summary_parts.append(clean_msg if len(raw_errors) == 1 else f"{field_key}: {clean_msg}")

    summary_message = "; ".join(summary_parts) if summary_parts else "Request validation failed."
    return summary_message, sanitized_errors, field_errors


class AppException(Exception):
    """Base domain/application exception mapped to a structured JSON error envelope."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details


class ConfigurationError(AppException):
    """Raised when required runtime configuration is missing or invalid."""

    def __init__(self, message: str = "Application configuration error.", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="CONFIGURATION_ERROR",
            details=details,
        )


class DatabaseUnavailableError(AppException):
    """Raised when PostgreSQL cannot be reached or fails health checks."""

    def __init__(self, message: str = "Database is currently unavailable.", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=503,
            error_code="DATABASE_UNAVAILABLE",
            details=details,
        )


class ResourceNotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Requested resource was not found.", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=404,
            error_code="RESOURCE_NOT_FOUND",
            details=details,
        )


class BadRequestError(AppException):
    """Raised when a client request violates domain or input constraints."""

    def __init__(self, message: str = "Invalid request.", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=400,
            error_code="BAD_REQUEST",
            details=details,
        )


class ConflictError(AppException):
    """Raised when creating or updating a resource conflicts with existing unique state."""

    def __init__(self, message: str = "Resource already exists.", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            status_code=409,
            error_code="CONFLICT",
            details=details,
        )


class UnauthorizedError(AppException):
    """Raised when authentication credentials are missing, invalid, or expired."""

    def __init__(
        self,
        message: str = "Authentication credentials are invalid or missing.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=401,
            error_code="UNAUTHORIZED",
            details=details,
        )


class ForbiddenError(AppException):
    """Raised when an authenticated user lacks required permissions for an action."""

    def __init__(
        self,
        message: str = "You do not have permission to perform this operation.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=403,
            error_code="FORBIDDEN",
            details=details,
        )


class TooManyRequestsError(AppException):
    """Raised when rate-limiting thresholds are exceeded."""

    def __init__(
        self,
        message: str = "Too many requests. Please wait before retrying.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            details=details,
        )


def _error_payload(
    code: str,
    message: str,
    details: dict[str, Any] | list[Any] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id_ctx.get(),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Attach centralized exception handlers to the FastAPI application."""

    @app.exception_handler(AppException)
    async def handle_app_exception(_request: Request, exc: AppException) -> JSONResponse:
        logger.warning(
            "Application exception raised",
            extra={"error_code": exc.error_code, "status_code": exc.status_code, "detail_message": exc.message},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.error_code, exc.message, exc.details),
            headers={"X-Request-ID": request_id_ctx.get()},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(_request: Request, exc: RequestValidationError) -> JSONResponse:
        encoded_errors = jsonable_encoder(exc.errors())
        summary_message, sanitized_errors, field_errors = _format_validation_errors(encoded_errors)
        logger.info(
            "Request validation failed",
            extra={"error_count": len(sanitized_errors), "fields": list(field_errors.keys())},
        )
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                "VALIDATION_ERROR",
                summary_message,
                {"errors": sanitized_errors, "field_errors": field_errors},
            ),
            headers={"X-Request-ID": request_id_ctx.get()},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail_msg = exc.detail if isinstance(exc.detail, str) else "HTTP error occurred."
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(f"HTTP_{exc.status_code}", detail_msg),
            headers={"X-Request-ID": request_id_ctx.get()},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                "INTERNAL_SERVER_ERROR",
                "An unexpected internal error occurred.",
            ),
            headers={"X-Request-ID": request_id_ctx.get()},
        )
