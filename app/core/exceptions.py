"""Domain exceptions + the handlers that turn them into a uniform JSON shape."""

import asyncio
import time
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings


class AppError(Exception):
    """Base class for every expected (handled) application error."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    error_code: str = "bad_request"
    message: str = "Something went wrong."

    def __init__(
        self,
        message: str | None = None,
        *,
        error_code: str | None = None,
        status_code: int | None = None,
        details: Any = None,
    ) -> None:
        self.message = message or self.message
        self.error_code = error_code or self.error_code
        self.status_code = status_code or self.status_code
        self.details = details
        super().__init__(self.message)


class BadRequestError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "bad_request"
    message = "Invalid request."


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    error_code = "unauthorized"
    message = "Authentication required."


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    error_code = "forbidden"
    message = "You do not have permission to perform this action."


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "not_found"
    message = "Resource not found."


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    error_code = "conflict"
    message = "Resource already exists."


class TooManyRequestsError(AppError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    error_code = "too_many_requests"
    message = "Too many requests. Please try again later."


class ServiceUnavailableError(AppError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "service_unavailable"
    message = "Service temporarily unavailable."


def _error_body(message: str, error_code: str, details: Any = None) -> dict[str, Any]:
    body: dict[str, Any] = {"success": False, "message": message, "error_code": error_code}
    if details is not None:
        body["details"] = details
    return body


def _cors_headers(request: Request) -> dict[str, str]:
    headers: dict[str, str] = {}
    origin = request.headers.get("origin")
    if origin and (origin in settings.ALLOWED_ORIGINS or "*" in settings.ALLOWED_ORIGINS):
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
        headers["Access-Control-Allow-Methods"] = "*"
        headers["Access-Control-Allow-Headers"] = "*"
    return headers


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 400:
            logger.warning(
                "Handled {} {} -> {} ({}): {}",
                request.method,
                request.url.path,
                exc.status_code,
                exc.error_code,
                exc.message,
            )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(exc.message, exc.error_code, exc.details),
            headers=_cors_headers(request),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        headers = _cors_headers(request)
        if getattr(exc, "headers", None):
            headers.update(exc.headers)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(str(exc.detail), f"http_{exc.status_code}"),
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in err["loc"][1:]) or "body",
                "message": err["msg"],
                "type": err["type"],
            }
            for err in exc.errors()
        ]
        logger.warning(
            "Validation failed on {} {}: {}", request.method, request.url.path, details
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_body("Validation failed.", "validation_error", details),
            headers=_cors_headers(request),
        )

    from pymongo.errors import (
        AutoReconnect,
        ConnectionFailure,
        NetworkTimeout,
        PyMongoError,
        ServerSelectionTimeoutError,
        WaitQueueTimeoutError,
    )

    _last_ping_time: float = 0.0
    _ping_tasks: set[asyncio.Task[Any]] = set()

    @app.exception_handler(PyMongoError)
    async def _mongo_error_handler(request: Request, exc: PyMongoError) -> JSONResponse:
        nonlocal _last_ping_time
        try:
            from app.db.mongodb import heal_connection
            heal_connection()
        except Exception:
            pass

        # Treat connection/pool/failover/timeout errors as transient 503s (warn, don't page Sentry).
        is_transient = isinstance(
            exc,
            (
                ConnectionFailure,
                ServerSelectionTimeoutError,
                NetworkTimeout,
                AutoReconnect,
                WaitQueueTimeoutError,
            ),
        )
        if is_transient:
            logger.warning(
                "Transient database failover/reconnect on {} {}: {}",
                request.method,
                request.url.path,
                exc,
            )
            now = time.monotonic()
            if now - _last_ping_time > 10.0:
                _last_ping_time = now
                try:
                    from app.db.mongodb import ping

                    task = asyncio.create_task(ping(timeout=5.0))
                    _ping_tasks.add(task)
                    task.add_done_callback(_ping_tasks.discard)
                except Exception:
                    pass
        else:
            logger.error("Database error on {} {}: {}", request.method, request.url.path, exc)

        headers = _cors_headers(request)
        headers["Retry-After"] = "2"

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=_error_body(
                "Database temporarily unavailable. Please retry in a few seconds.",
                "database_unavailable",
            ),
            headers=headers,
        )

    @app.exception_handler(TimeoutError)
    async def _timeout_error_handler(request: Request, exc: TimeoutError) -> JSONResponse:
        try:
            from app.db.mongodb import heal_connection
            heal_connection()
        except Exception:
            pass
        logger.warning("Operation timeout on {} {}: {}", request.method, request.url.path, exc)
        headers = _cors_headers(request)
        headers["Retry-After"] = "2"
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=_error_body(
                "Operation timed out. Please retry in a few seconds.",
                "operation_timeout",
            ),
            headers=headers,
        )

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.opt(exception=exc).error(
            "Unhandled error on {} {}", request.method, request.url.path
        )
        message = str(exc) if settings.DEBUG else "Internal server error."
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_body(message, "internal_server_error"),
            headers=_cors_headers(request),
        )
