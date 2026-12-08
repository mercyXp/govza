"""Health and readiness endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.integrations.llm.provider import LLMProvider

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    """Liveness check."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
    }


@router.get("/health/ready")
async def readiness(db: Session = Depends(get_db)):
    """Readiness check verifying database connectivity and integration configuration."""
    settings = get_settings()
    db_ok = False
    db_error = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = str(exc)

    llm_status = await LLMProvider().health_check()

    return {
        "status": "ready" if db_ok else "degraded",
        "database": {"connected": db_ok, "dialect": "postgresql" if settings.is_postgres else "sqlite", "error": db_error},
        "ai": llm_status,
        "twilio": {
            "voice_configured": settings.twilio_voice_configured,
            "sms_configured": settings.twilio_sms_configured,
            "phone_number_configured": bool(settings.twilio_phone_number),
            "websocket_url_configured": bool(settings.twilio_websocket_url),
        },
    }
