"""FastAPI application entrypoint for GovZa Voice."""

from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.routes import (
    admin_knowledge,
    admin_operations,
    admin_services,
    auth,
    health,
    public,
    twilio,
)
from app.core.config import get_settings
from app.core.logging import configure_logging, request_id_ctx
from app.db.seed import run_seed
from app.db.session import Base, SessionLocal, engine

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema (when SQLite local dev) and run idempotent seeders."""
    if not settings.is_postgres:
        Base.metadata.create_all(bind=engine)
    try:
        with SessionLocal() as db:
            run_seed(db)
    except Exception as exc:
        logger.warning("Startup seed skipped or failed: %s", exc)
    yield


app = FastAPI(
    title="GovZa Voice API",
    description="Real-time Voice AI government-services assistant backend for Zambia (PACRA & ZRA).",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    token = request_id_ctx.set(req_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response
    except Exception:
        logger.exception("Unhandled error for %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal error occurred.", "request_id": req_id},
        )
    finally:
        request_id_ctx.reset(token)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(public.router)
app.include_router(twilio.router)
app.include_router(admin_services.router)
app.include_router(admin_knowledge.router)
app.include_router(admin_operations.router)
