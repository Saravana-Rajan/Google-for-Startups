"""HTTP middleware for the HireJays FastAPI app.

Exposes:
    * :func:`add_request_logging` — installs a Starlette ``BaseHTTPMiddleware``
      that logs every request with method, path, status code and duration.
    * :func:`add_error_handling` — installs JSON error handlers so any
      uncaught exception inside a route returns a uniform JSON envelope
      instead of an HTML stack trace.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("aanya.http")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Tag every request with a uuid4 and log timing information.

    The request id is propagated to clients via the
    ``X-Request-ID`` response header so frontend bug reports can be
    correlated with the backend log line.
    """

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        """Log the request, run the handler, and log the response.

        Args:
            request: Incoming Starlette request.
            call_next: Next handler in the middleware chain.

        Returns:
            The (possibly augmented) response.
        """

        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            logger.exception(
                "request_failed id=%s method=%s path=%s elapsed_ms=%.1f exc=%r",
                request_id,
                request.method,
                request.url.path,
                elapsed_ms,
                exc,
            )
            raise
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        logger.info(
            "request id=%s method=%s path=%s status=%s elapsed_ms=%.1f",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        response.headers["X-Request-ID"] = request_id
        return response


def add_request_logging(app: FastAPI) -> None:
    """Install :class:`RequestLoggingMiddleware` on ``app``.

    Args:
        app: The FastAPI application to mutate.
    """

    app.add_middleware(RequestLoggingMiddleware)


def add_error_handling(app: FastAPI) -> None:
    """Install JSON error handlers for HTTP, validation and unhandled errors.

    Args:
        app: The FastAPI application to mutate.
    """

    @app.exception_handler(HTTPException)
    async def _http_exc_handler(  # noqa: WPS430 - nested func is the FastAPI pattern
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "code": "HTTP_ERROR",
                "path": request.url.path,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exc_handler(  # noqa: WPS430
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": "request validation failed",
                "code": "VALIDATION_ERROR",
                "details": exc.errors(),
                "path": request.url.path,
            },
        )

    @app.exception_handler(Exception)
    async def _unhandled_exc_handler(  # noqa: WPS430
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("unhandled error on %s: %r", request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal server error",
                "code": "INTERNAL_ERROR",
                "path": request.url.path,
            },
        )


__all__: list[str] = [
    "RequestLoggingMiddleware",
    "add_request_logging",
    "add_error_handling",
]
