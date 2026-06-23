from __future__ import annotations

from contextlib import asynccontextmanager

from affiliate_shared.errors import install_exception_handlers
from affiliate_shared.health import basic_health_router
from affiliate_shared.logging import CorrelationIdMiddleware, configure_logging, get_logger
from affiliate_shared.metrics import install_metrics
from affiliate_shared.telemetry import init_tracing
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.applications import router as applications_router
from app.core.config import get_settings
from app.db import get_engine

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level)
    init_tracing(app, settings.otel_service_name, settings.otel_exporter_otlp_endpoint)
    logger.info("service.startup", service=settings.service_name)
    yield
    await get_engine().dispose()
    logger.info("service.shutdown", service=settings.service_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Campaign Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(CorrelationIdMiddleware)
    install_exception_handlers(app)
    install_metrics(app, service_name=settings.service_name)

    async def _readiness_check() -> dict[str, bool]:
        try:
            async with get_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
            return {"db": True}
        except Exception:
            return {"db": False}

    app.include_router(basic_health_router(_readiness_check))
    app.include_router(campaigns_router)
    app.include_router(applications_router)
    return app


app = create_app()
