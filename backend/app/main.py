"""FastAPI application entrypoint and factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_v1_router
from app.api.v1.endpoints.health import get_health_service
from app.core.config import Settings, get_settings
from app.core.database import dispose_engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import RequestLoggingMiddleware, configure_logging
from app.schemas.health import AppHealthResponse
from app.services.health_service import HealthService

logger = logging.getLogger("examseat.app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    settings = get_settings()
    logger.info(
        "Starting ExamSeat API",
        extra={
            "app_name": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
        },
    )
    yield
    dispose_engine()
    logger.info("ExamSeat API shutdown complete")


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = custom_settings or get_settings()
    configure_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    )

    if custom_settings is not None:
        application.dependency_overrides[get_settings] = lambda: custom_settings

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestLoggingMiddleware)
    register_exception_handlers(application)

    @application.get(
        "/health",
        response_model=AppHealthResponse,
        tags=["Health"],
        summary="Application root health check",
    )
    def read_root_health(
        app_settings: Annotated[Settings, Depends(get_settings)],
        health_service: Annotated[HealthService, Depends(get_health_service)],
    ) -> AppHealthResponse:
        """Return root application health metadata."""
        return health_service.get_app_health(settings=app_settings)

    application.include_router(api_v1_router)
    return application


app = create_app()
