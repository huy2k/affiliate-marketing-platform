"""Health check helpers (live + ready)."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI

from fastapi import APIRouter

ReadyCheck = Callable[[], Awaitable[bool]]


def install_health_routes(app: "FastAPI", ready_checks: list[ReadyCheck] | None = None) -> None:
    @app.get("/health/live", include_in_schema=False)
    async def live() -> dict:
        return {"status": "live"}

    @app.get("/health/ready", include_in_schema=False)
    async def ready() -> dict:
        if ready_checks:
            for check in ready_checks:
                if not await check():
                    return {"status": "not_ready"}
        return {"status": "ready"}


def basic_health_router(readiness_check: Callable[[], Awaitable[dict[str, bool]]] | None = None) -> APIRouter:
    router = APIRouter()

    @router.get("/health/live", include_in_schema=False)
    async def live() -> dict:
        return {"status": "ok", "success": True}

    @router.get("/health/ready", include_in_schema=False)
    async def ready() -> dict:
        if readiness_check:
            res = await readiness_check()
            if not all(res.values()):
                from fastapi import HTTPException
                raise HTTPException(status_code=503, detail=res)
            return {"status": "ok", "success": True, "components": res}
        return {"status": "ok", "success": True}

    return router

