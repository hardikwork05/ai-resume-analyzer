"""Global exception handlers for the FastAPI application.

WHY THIS EXISTS:
---------------
Without global error handlers, every route handler needs its own try/except
blocks, which leads to duplicated error-handling code. Global handlers let us
define error responses in ONE place and keep route handlers clean.

HOW IT WORKS:
-------------
FastAPI lets you register exception handlers for specific exception types.
When any route raises one of these exceptions, FastAPI calls the matching
handler instead of returning a generic 500 error.

ARCHITECTURE NOTE:
------------------
This is the "error boundary" pattern — errors bubble up from services to
routes to these handlers. The handlers translate Python exceptions into
HTTP responses with proper status codes and JSON bodies.

REAL-WORLD PARALLEL:
--------------------
Every production API (Stripe, GitHub, Twilio) returns structured error
responses. A raw Python traceback in production is a security risk and
a terrible developer experience.
"""

import logging
import time
from collections.abc import Callable

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("app")


# ---------------------------------------------------------------------------
# Exception Handlers — registered on the FastAPI app instance
# ---------------------------------------------------------------------------

async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Handle ValueError exceptions raised by service-layer validation.

    Service methods raise ValueError for business-rule violations like
    'Email already registered' or 'Resume not found'. We convert these
    into 400 Bad Request responses.
    """
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "validation_error",
            "detail": str(exc),
            "path": str(request.url.path),
        },
    )


async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle Pydantic validation errors.

    These occur when request body data doesn't match the expected schema.
    For example, missing required fields or wrong data types.
    """
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "schema_validation_error",
            "detail": exc.errors(),
            "path": str(request.url.path),
        },
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions.

    In production, we NEVER expose internal error details to the client.
    We log the full traceback server-side and return a generic message.
    """
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_server_error",
            "detail": "An unexpected error occurred. Please try again later.",
            "path": str(request.url.path),
        },
    )


# ---------------------------------------------------------------------------
# Request Logging Middleware
# ---------------------------------------------------------------------------

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request with method, path, status code, and duration.

    WHY MIDDLEWARE:
    Middleware wraps EVERY request. It runs before the route handler and
    after the response is generated. This is the right place for cross-cutting
    concerns that apply to ALL routes (logging, timing, CORS, auth).

    Think of middleware as an onion — each middleware is a layer. The request
    passes through each layer going in, hits the route handler, then passes
    back through each layer going out.
    """

    async def dispatch(self, request: Request, call_next: Callable):
        start_time = time.perf_counter()

        response = await call_next(request)

        # Calculate how long the request took
        duration_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "%s %s → %d (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )

        # Add timing header so clients can see server-side latency
        response.headers["X-Process-Time-Ms"] = f"{duration_ms:.1f}"
        return response


# ---------------------------------------------------------------------------
# Registration Helper
# ---------------------------------------------------------------------------

def register_error_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the app.

    Called from main.py during app construction. Keeping registration
    in a helper keeps main.py clean and focused on wiring.
    """
    app.add_exception_handler(ValueError, value_error_handler)
    app.add_exception_handler(ValidationError, validation_error_handler)
    app.add_exception_handler(Exception, general_exception_handler)
