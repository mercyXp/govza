"""Public endpoints for the GovZa Voice website (no secrets or PII exposed)."""

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.core.security import mask_phone_number, normalize_phone_number
from app.db.session import get_db
from app.models import Call, CallerProfile, Conversation, GovernmentService, Institution
from app.schemas import OutboundCallRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/public", tags=["public"])


@router.get("/status")
async def public_status():
    """Public phone/service availability metadata without exposing internal secrets."""
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "voice_line_configured": settings.twilio_voice_configured,
        "phone_number": settings.twilio_phone_number if settings.twilio_voice_configured else None,
        "outbound_passcode_required": bool(settings.demo_call_passcode),
        "outbound_call_time_limit_seconds": settings.outbound_demo_max_seconds,
        "supported_languages": ["English"],
        "planned_languages": ["Bemba", "Nyanja", "Tonga", "Lozi"],
        "disclaimer": (
            "GovZa Voice is an independent government-services guidance assistant and is not an official "
            "government portal. It does not submit applications or process official payments."
        ),
    }


@router.get("/institutions")
async def list_public_institutions(db: Session = Depends(get_db)):
    institutions = db.scalars(
        select(Institution).where(Institution.is_active.is_(True)).order_by(Institution.code)
    ).all()
    return [
        {
            "id": str(i.id),
            "code": i.code,
            "name": i.name,
            "short_name": i.short_name,
            "description": i.description,
            "official_website": i.official_website,
            "contact_phone": i.contact_phone,
            "contact_email": i.contact_email,
        }
        for i in institutions
    ]


@router.get("/services")
async def list_public_services(
    institution: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    stmt = (
        select(GovernmentService)
        .join(Institution)
        .options(
            joinedload(GovernmentService.institution),
            joinedload(GovernmentService.fees),
        )
        .where(GovernmentService.is_published.is_(True))
    )
    if institution:
        stmt = stmt.where(Institution.code == institution.upper())
    if category:
        stmt = stmt.where(GovernmentService.category.ilike(f"%{category}%"))

    services = db.scalars(stmt.order_by(GovernmentService.name)).unique().all()
    if q:
        ql = q.lower()
        services = [
            s
            for s in services
            if ql in s.name.lower()
            or ql in s.description.lower()
            or ql in (s.plain_language_summary or "").lower()
            or ql in s.institution.code.lower()
        ]

    return [
        {
            "id": str(s.id),
            "slug": s.slug,
            "name": s.name,
            "category": s.category,
            "institution": {
                "code": s.institution.code,
                "name": s.institution.name,
            },
            "description": s.description,
            "plain_language_summary": s.plain_language_summary,
            "estimated_processing_time": s.estimated_processing_time,
            "official_website": s.official_website,
            "verification_status": s.verification_status,
            "last_verified_at": s.last_verified_at.isoformat() if s.last_verified_at else None,
            "fees_summary": [
                {
                    "fee_name": f.fee_name,
                    "display_text": (
                        f"{f.currency} {f.amount:,.2f}"
                        if f.verification_status == "verified" and f.amount is not None
                        else "Fee not currently verified. Please confirm with the relevant institution."
                    ),
                    "verification_status": f.verification_status,
                }
                for f in s.fees
            ],
        }
        for s in services
    ]


@router.get("/services/{slug}")
async def get_public_service(slug: str, db: Session = Depends(get_db)):
    svc = db.scalar(
        select(GovernmentService)
        .options(
            joinedload(GovernmentService.institution),
            joinedload(GovernmentService.requirements),
            joinedload(GovernmentService.documents),
            joinedload(GovernmentService.fees),
        )
        .where(GovernmentService.slug == slug, GovernmentService.is_published.is_(True))
    )
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")

    return {
        "id": str(svc.id),
        "slug": svc.slug,
        "name": svc.name,
        "category": svc.category,
        "institution": {
            "id": str(svc.institution.id),
            "code": svc.institution.code,
            "name": svc.institution.name,
            "official_website": svc.institution.official_website,
        },
        "description": svc.description,
        "plain_language_summary": svc.plain_language_summary,
        "eligibility": svc.eligibility,
        "procedure_summary": svc.procedure_summary,
        "estimated_processing_time": svc.estimated_processing_time,
        "official_website": svc.official_website,
        "official_application_link": svc.official_application_link,
        "contact_information": svc.contact_information,
        "notes_and_limitations": svc.notes_and_limitations,
        "verification_status": svc.verification_status,
        "last_verified_at": svc.last_verified_at.isoformat() if svc.last_verified_at else None,
        "requirements": [
            {
                "id": str(r.id),
                "step_number": r.step_number,
                "title": r.title,
                "description": r.description,
                "is_mandatory": r.is_mandatory,
                "applies_to": r.applies_to,
                "source_url": r.source_url,
            }
            for r in svc.requirements
        ],
        "documents": [
            {
                "id": str(d.id),
                "document_name": d.document_name,
                "description": d.description,
                "is_mandatory": d.is_mandatory,
                "applicable_condition": d.applicable_condition,
            }
            for d in svc.documents
        ],
        "fees": [
            {
                "id": str(f.id),
                "fee_name": f.fee_name,
                "fee_category": f.fee_category,
                "amount": str(f.amount) if (f.verification_status == "verified" and f.amount is not None) else None,
                "currency": f.currency,
                "is_variable": f.is_variable,
                "fee_notes": f.fee_notes,
                "verification_status": f.verification_status,
                "source_url": f.source_url,
                "last_verified_at": f.last_verified_at.isoformat() if f.last_verified_at else None,
            }
            for f in svc.fees
        ],
    }


@router.post("/call-me")
@limiter.limit("2/minute;5/hour")
async def trigger_outbound_demo_call(
    payload: OutboundCallRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Hosted outbound call trigger for judges and callers.
    Protected by per-IP rate limits (2/min, 5/hr), per-destination cooldown, optional passcode,
    explicit consent, and a 5-minute (300s) Twilio call duration cap.
    """
    settings = get_settings()
    if settings.demo_call_passcode:
        candidate = (payload.passcode or "").strip()
        if not candidate or not secrets.compare_digest(candidate, settings.demo_call_passcode):
            raise HTTPException(
                status_code=403,
                detail="Valid demo passcode is required to initiate an outbound call.",
            )

    if not payload.consent_granted:
        raise HTTPException(
            status_code=400,
            detail="Explicit consent is required before GovZa can place an outbound call.",
        )

    normalized = normalize_phone_number(payload.phone_number, default_region="ZM")
    if not normalized:
        raise HTTPException(
            status_code=400,
            detail="Invalid phone number. Please enter a valid E.164 or Zambian (+260) phone number.",
        )

    # Anti-fraud per-destination hourly cap
    masked = mask_phone_number(normalized)
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    recent_to_number = (
        db.scalar(
            select(func.count(Call.id)).where(
                Call.direction == "outbound",
                Call.from_number_masked == masked,
                Call.started_at >= one_hour_ago,
            )
        )
        or 0
    )
    if recent_to_number >= settings.outbound_demo_per_phone_hourly_limit:
        raise HTTPException(
            status_code=429,
            detail="Hourly outbound demo call limit reached for this phone number. Please try again later.",
        )

    if not settings.twilio_voice_configured:
        return {
            "initiated": False,
            "status": "unconfigured",
            "max_duration_seconds": settings.outbound_demo_max_seconds,
            "message": (
                "Twilio Voice credentials are not configured yet in this environment. "
                "Configure TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, and "
                "TWILIO_WEBHOOK_BASE_URL to enable live outbound calls."
            ),
        }

    webhook_base = (settings.twilio_webhook_base_url or str(request.base_url)).rstrip("/")
    incoming_url = f"{webhook_base}/api/v1/twilio/voice/incoming"
    status_url = f"{webhook_base}/api/v1/twilio/voice/status"

    try:
        from twilio.rest import Client

        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        tw_call = client.calls.create(
            to=normalized,
            from_=settings.twilio_phone_number,
            url=incoming_url,
            method="POST",
            time_limit=settings.outbound_demo_max_seconds,
            status_callback=status_url,
            status_callback_event=["initiated", "ringing", "answered", "completed"],
            status_callback_method="POST",
        )

        caller = db.scalar(select(CallerProfile).where(CallerProfile.phone_e164 == normalized))
        if not caller:
            caller = CallerProfile(phone_e164=normalized, masked_phone=masked)
            db.add(caller)
            db.flush()

        conv = Conversation(
            caller_id=caller.id,
            channel="twilio_voice",
            status="active",
            state_json={"caller_phone": normalized, "direction": "outbound"},
        )
        db.add(conv)
        db.flush()

        db.add(
            Call(
                conversation_id=conv.id,
                twilio_call_sid=tw_call.sid,
                from_number_masked=masked,
                to_number=settings.twilio_phone_number,
                direction="outbound",
                is_simulated=False,
                status="initiated",
                current_agent_state="dialing",
            )
        )
        db.commit()

        return {
            "initiated": True,
            "status": tw_call.status or "queued",
            "call_sid": tw_call.sid,
            "recipient_masked": masked,
            "message": "GovZa is calling your phone now. Please answer to speak with the agent.",
        }
    except Exception as exc:
        logger.exception("Outbound Twilio call trigger failed: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Unable to initiate outbound Twilio call. Check Twilio configuration and geo-permissions.",
        )

