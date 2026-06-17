"""Application error hierarchy + global FastAPI exception handler.

Convention: AppError subclasses carry an `error_code` and HTTP status. The handler
serializes them into the standard ApiResponse envelope.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from affiliate_shared.logging import get_logger

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = get_logger(__name__)


class AppError(Exception):
    error_code: str = "internal_error"
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, message: str | None = None, *, details: dict | None = None) -> None:
        super().__init__(message or self.error_code)
        self.message = message or self.error_code
        self.details = details or {}


class NotFoundError(AppError):
    error_code = "not_found"
    status_code = status.HTTP_404_NOT_FOUND


class ConflictError(AppError):
    error_code = "conflict"
    status_code = status.HTTP_409_CONFLICT


class ValidationError(AppError):
    error_code = "validation_error"
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY


class UnauthorizedError(AppError):
    error_code = "unauthorized"
    status_code = status.HTTP_401_UNAUTHORIZED


class ForbiddenError(AppError):
    error_code = "forbidden"
    status_code = status.HTTP_403_FORBIDDEN


class ServiceUnavailableError(AppError):
    error_code = "service_unavailable"
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


def _envelope(success: bool, data: object | None, error: dict | None) -> dict:
    return {"success": success, "data": data, "error": error}


def install_exception_handlers(app: "FastAPI") -> None:
    @app.exception_handler(AppError)
    async def _app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        logger.info(
            "app_error",
            error_code=exc.error_code,
            status_code=exc.status_code,
            message=exc.message,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(
                False,
                None,
                {"code": exc.error_code, "message": exc.message, "details": exc.details},
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_envelope(
                False,
                None,
                {
                    "code": "validation_error",
                    "message": "Invalid request payload",
                    "details": {"errors": exc.errors()},
                },
            ),
        )

    @app.exception_handler(HTTPException)
    async def _http_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(
                False,
                None,
                {"code": str(exc.detail), "message": str(exc.detail), "details": {}},
            ),
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", error=str(exc))
        return JSONResponse(
            status_code=500,
            content=_envelope(
                False,
                None,
                {"code": "internal_error", "message": "Internal server error", "details": {}},
            ),
        )
