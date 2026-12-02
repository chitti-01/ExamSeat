"""Health check Pydantic response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AppHealthResponse(BaseModel):
    """Application readiness and version health response."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    api_version: str | None = None
    timestamp: datetime


class DatabaseHealthResponse(BaseModel):
    """PostgreSQL connectivity health check response."""

    status: Literal["ok", "unhealthy"]
    database: Literal["connected", "disconnected"]
    latency_ms: float | None = None
    server_version: str | None = None
    detail: str | None = None
    timestamp: datetime
