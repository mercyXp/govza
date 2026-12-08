"""Twilio webhook signature validation and TwiML builders."""

from __future__ import annotations

import logging
from typing import Mapping, Optional
from xml.sax.saxutils import escape
from fastapi import Request

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def verify_twilio_request(request: Request, form_params: Mapping[str, str]) -> bool:
    """
    Validate X-Twilio-Signature header when TWILIO_AUTH_TOKEN and TWILIO_VALIDATE_SIGNATURE are enabled.
    Returns True if valid or if validation is disabled for local dev without Twilio auth token.
    """
    settings = get_settings()
    if not settings.twilio_validate_signature:
        return True
    if not settings.twilio_auth_token:
        # Without auth token, signature cannot be verified; reject in production!
        if settings.app_env == "production":
            logger.error("Twilio webhook rejected: TWILIO_AUTH_TOKEN missing in production.")
            return False
        return True

    signature = request.headers.get("X-Twilio-Signature", "")
    if not signature:
        return False

    from twilio.request_validator import RequestValidator

    validator = RequestValidator(settings.twilio_auth_token)
    proto = request.headers.get("X-Forwarded-Proto", request.url.scheme)
    host = request.headers.get("X-Forwarded-Host", request.headers.get("host", request.url.netloc))
    url = f"{proto}://{host}{request.url.path}"
    if request.url.query:
        url = f"{url}?{request.url.query}"

    return validator.validate(url, dict(form_params), signature)


def build_conversation_relay_twiml(
    *,
    websocket_url: str,
    welcome_greeting: str,
    connect_action_url: Optional[str] = None,
    tts_provider: str = "ElevenLabs",
    voice: str = "Jessica",
    transcription_provider: str = "Deepgram",
    speech_model: str = "nova-2-general",
    language: str = "en-US",
) -> str:
    """Construct valid TwiML <Response><Connect><ConversationRelay .../></Connect></Response>."""
    action_attr = f' action="{escape(connect_action_url)}"' if connect_action_url else ""
    greeting_attr = escape(welcome_greeting, {'"': "&quot;"})
    ws_attr = escape(websocket_url, {'"': "&quot;"})

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Response>\n"
        f"  <Connect{action_attr}>\n"
        "    <ConversationRelay\n"
        f'      url="{ws_attr}"\n'
        f'      welcomeGreeting="{greeting_attr}"\n'
        f'      ttsProvider="{escape(tts_provider)}"\n'
        f'      voice="{escape(voice)}"\n'
        f'      transcriptionProvider="{escape(transcription_provider)}"\n'
        f'      speechModel="{escape(speech_model)}"\n'
        f'      language="{escape(language)}"\n'
        '      interruptible="true"\n'
        '      interruptSensitivity="medium"\n'
        '      dtmfDetection="true"\n'
        "    />\n"
        "  </Connect>\n"
        "</Response>"
    )


def build_voice_fallback_twiml(message: Optional[str] = None) -> str:
    """Return graceful TwiML when the primary voice handler fails."""
    text = message or (
        "We're sorry. GovZa is temporarily unable to process your request. "
        "Please try again shortly. Thank you for calling GovZa."
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Response>\n"
        f"  <Say>{escape(text)}</Say>\n"
        "  <Hangup/>\n"
        "</Response>"
    )


def build_sms_reply_twiml(message: str) -> str:
    """Return valid Messaging TwiML <Response><Message>...</Message></Response>."""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Response>\n"
        f"  <Message>{escape(message)}</Message>\n"
        "</Response>"
    )
