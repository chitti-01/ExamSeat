"""Top-level API v1 router registration."""

from fastapi import APIRouter

from app.api.v1.endpoints import health
from app.core.config import get_settings

settings = get_settings()

api_v1_router = APIRouter(prefix=settings.api_v1_prefix)
api_v1_router.include_router(health.router)
