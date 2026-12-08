"""Real Twilio Programmable Messaging service with consent, validation, and status tracking."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional
import uuid
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import mask_phone_number, normalize_phone_number
from app.models import SmsMessage

logger = logging.getLogger(__name__)


def send_sms_via_twilio(
    db: Session,
    *,
    recipient_phone: str,
    body: str,
    consent_granted: bool,
    conversation_id: Optional[uuid.UUID] = None,
    caller_id: Optional[uuid.UUID] = None,
) -> dict:
    """
    Validate phone number and consent, persist an SmsMessage record, and send via Twilio.
    Never claims delivery success if credentials are missing or Twilio returns an error.
    """
    if not consent_granted:
        return {
            "sent": False,
            "status": "consent_required",
            "error": "Caller consent is required before sending an SMS.",
        }

    normalized = normalize_phone_number(recipient_phone, default_region="ZM")
    if not normalized:
        return {
            "sent": False,
            "status": "invalid_phone",
            "error": "Invalid phone number. Please provide a valid Zambia (+260) or international E.164 phone number.",
        }

    masked = mask_phone_number(normalized)
    sms_record = SmsMessage(
        conversation_id=conversation_id,
        caller_id=caller_id,
        recipient_e164=normalized,
        recipient_masked=masked,
        body=body.strip(),
        consent_granted=True,
        status="queued",
    )
    db.add(sms_record)
    db.flush()

    settings = get_settings()
    if not settings.twilio_sms_configured:
        sms_record.status = "unconfigured"
        sms_record.error_message = (
            "Twilio SMS credentials are not configured (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, "
            "and TWILIO_PHONE_NUMBER or TWILIO_MESSAGING_SERVICE_SID required)."
        )
        db.commit()
        return {
            "sent": False,
            "sms_id": str(sms_record.id),
            "recipient_masked": masked,
            "status": "unconfigured",
            "error": sms_record.error_message,
        }

    try:
        from twilio.rest import Client

        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        create_kwargs: dict = {
            "to": normalized,
            "body": body.strip(),
        }
        if settings.twilio_messaging_service_sid:
            create_kwargs["messaging_service_sid"] = settings.twilio_messaging_service_sid
        else:
            create_kwargs["from_"] = settings.twilio_phone_number

        if settings.twilio_webhook_base_url:
            base = settings.twilio_webhook_base_url.rstrip("/")
            create_kwargs["status_callback"] = f"{base}/api/v1/twilio/sms/status"

        msg = client.messages.create(**create_kwargs)
        sms_record.twilio_message_sid = msg.sid
        sms_record.status = msg.status or "queued"
        sms_record.sent_at = datetime.now(timezone.utc)
        db.commit()

        return {
            "sent": True,
            "sms_id": str(sms_record.id),
            "twilio_message_sid": msg.sid,
            "recipient_masked": masked,
            "status": sms_record.status,
        }
    except Exception as exc:
        logger.exception("Twilio SMS send failed for sms_id=%s", sms_record.id)
        sms_record.status = "failed"
        sms_record.error_message = str(exc)[:500]
        db.commit()
        return {
            "sent": False,
            "sms_id": str(sms_record.id),
            "recipient_masked": masked,
            "status": "failed",
            "error": "SMS delivery failed at provider.",
        }
