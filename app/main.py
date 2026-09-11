"""FastAPI application entry point.

WHY create_app() PATTERN:
-------------------------
We wrap app construction in a function (called the "application factory"
pattern) for three reasons:

1. TESTING: Tests can call create_app() to get a fresh app instance with
   different configuration (e.g., test database, mock services).

2. WORKERS: Celery workers import the config module but shouldn't create
   a FastAPI app. The factory pattern prevents accidental side effects.

3. CONFIGURATION: Different environments (dev/staging/prod) can pass
   different settings to the factory.

This pattern is used by Flask (create_app), Django (WSGI application),
and most production Python web frameworks.

LIFESPAN HOOK:
--------------
FastAPI's lifespan context manager replaces the older @app.on_event("startup")
and @app.on_event("shutdown") decorators. It's the recommended way to manage
shared resources like database connections and cache clients.

Think of it as "setup before the first request, cleanup after the last request."
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.error_handlers import RequestLoggingMiddleware, register_error_handlers
from app.db.mongodb import close_mongo_client, init_mongo_indexes
from app.db.redis_client import close_redis_client

# ---------------------------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------------------------
# Configure logging BEFORE app creation so all modules use the same format.
# In production, you'd use structured logging (JSON format) for log aggregation
# tools like Datadog, Elasticsearch, or CloudWatch.

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage shared connections with FastAPI's lifespan hook.

    STARTUP (before yield):
        - Create MongoDB indexes
        - Log that the app is ready

    SHUTDOWN (after yield):
        - Close MongoDB connection pool
        - Close Redis connection

    WHY: Database connections are expensive to create. We create them once
    at startup and share them across all requests. Closing them at shutdown
    prevents resource leaks.
    """
    logger.info("Starting %s in %s mode", settings.app_name, settings.app_env)
    await init_mongo_indexes()
    logger.info("MongoDB indexes initialized")
    yield
    await close_mongo_client()
    await close_redis_client()
    logger.info("Shutdown complete — all connections closed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    ORDER MATTERS:
    1. Create the app with metadata (title, description, version)
    2. Register error handlers (catch exceptions globally)
    3. Add middleware (logging, CORS — runs on every request)
    4. Include routers (API endpoints)

    Middleware is applied in REVERSE order — the last middleware added
    runs first. This is the "onion" model:
        Request → Logging → CORS → Route Handler → CORS → Logging → Response
    """
    app = FastAPI(
        title=settings.app_name,
        description=(
            "Production-style AI backend for resume analysis, ATS optimization, "
            "job-description matching, semantic search, and career guidance. "
            "Built with FastAPI, MongoDB, Redis, FAISS, OpenAI, LangChain, and Celery."
        ),
        version="0.1.0",
        lifespan=lifespan,
        # These customize the Swagger UI documentation page
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # --- Error Handlers ---
    # Register BEFORE middleware so errors in middleware are also caught
    register_error_handlers(app)

    # --- Middleware ---
    # CORS (Cross-Origin Resource Sharing):
    # Browsers block requests from one domain to another by default.
    # CORS headers tell the browser "it's okay, this API accepts requests
    # from these origins." Without CORS, no frontend can call your API.
    #
    # Origins come from CORS_ORIGINS (comma separated) so deployments differ by
    # config rather than by code.
    #
    # This was allow_origins=["*"] together with allow_credentials=True, which
    # browsers reject outright: the spec forbids a wildcard origin on a
    # credentialed request. Auth here travels in an Authorization header rather
    # than a cookie, so credentials are not needed at all.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # Request logging — logs every request with timing
    app.add_middleware(RequestLoggingMiddleware)

    # --- Routers ---
    app.include_router(api_router, prefix="/api/v1")

    return app


app = create_app()
