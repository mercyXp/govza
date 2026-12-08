"""Twilio Voice, Conversation Relay WebSocket, SMS status callbacks, and local agent simulator."""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.orchestration.orchestrator import (
    GovZaOrchestrator,
    finalize_conversation,
    handle_interrupt,
)
from app.api.deps import require_permission
from app.core.config import get_settings
from app.core.security import mask_phone_number, normalize_phone_number
from app.db.session import SessionLocal, get_db
from app.integrations.twilio.signature import (
    build_conversation_relay_twiml,
    build_sms_reply_twiml,
    build_voice_fallback_twiml,
    verify_twilio_request,
)
from app.models import (
    Call,
    CallerProfile,
    CallMessage,
    Conversation,
    SmsMessage,
    SystemSetting,
    User,
)
from app.schemas import (
    SimulateEndRequest,
    SimulateInterruptRequest,
    SimulateStartRequest,
    SimulateTurnRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["twilio-and-agent"])

_STATUS_MAP = {
    "initiated": "initiated",
    "ringing": "ringing",
    "in-progress": "in_progress",
    "completed": "completed",
    "failed": "failed",
    "busy": "busy",
    "no-answer": "no_answer",
    "canceled": "failed",
}


def _get_or_create_caller(db: Session, raw_phone: Optional[str]) -> tuple[Optional[CallerProfile], Optional[str], str]:
    normalized = normalize_phone_number(raw_phone, default_region="ZM") if raw_phone else None
    masked = mask_phone_number(normalized or raw_phone)
    if not normalized:
        return None, None, masked

    caller = db.scalar(select(CallerProfile).where(CallerProfile.phone_e164 == normalized))
    if not caller:
        caller = CallerProfile(phone_e164=normalized, masked_phone=masked)
        db.add(caller)
        db.flush()
    return caller, normalized, masked


def _get_agent_cfg(db: Session) -> dict:
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == "agent_config"))
    return row.value_json if row else {}


@router.post("/api/v1/twilio/voice/incoming")
async def twilio_voice_incoming(request: Request, db: Session = Depends(get_db)):
    """Twilio incoming voice webhook returning TwiML <Connect><ConversationRelay>."""
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}

    if not await verify_twilio_request(request, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    settings = get_settings()
    call_sid = params.get("CallSid") or f"SIM-{uuid.uuid4().hex[:12]}"
    from_number = params.get("From")
    to_number = params.get("To") or settings.twilio_phone_number

    caller, normalized_phone, masked_phone = _get_or_create_caller(db, from_number)
    agent_cfg = _get_agent_cfg(db)
    greeting = agent_cfg.get("greeting") or settings.agent_default_greeting

    conv = Conversation(
        caller_id=caller.id if caller else None,
        channel="twilio_voice",
        status="active",
        language=agent_cfg.get("language", settings.twilio_language),
        state_json={"caller_phone": normalized_phone} if normalized_phone else {},
    )
    db.add(conv)
    db.flush()

    call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
    if not call:
        call = Call(
            conversation_id=conv.id,
            twilio_call_sid=call_sid,
            from_number_masked=masked_phone,
            to_number=to_number,
            direction="inbound",
            is_simulated=False,
            status="in_progress",
            current_agent_state="greeting",
        )
        db.add(call)

    db.add(
        CallMessage(
            conversation_id=conv.id,
            role="assistant",
            content=greeting,
            spoken_content=greeting,
            sequence_number=1,
        )
    )
    db.commit()

    ws_url = settings.twilio_websocket_url
    if not ws_url:
        base = settings.twilio_webhook_base_url or str(request.base_url).rstrip("/")
        ws_scheme = "wss" if base.startswith("https") else "ws"
        host = base.replace("https://", "").replace("http://", "").rstrip("/")
        ws_url = f"{ws_scheme}://{host}/api/v1/twilio/ws"

    http_base = (settings.twilio_webhook_base_url or str(request.base_url)).rstrip("/")
    connect_action_url = f"{http_base}/api/v1/twilio/voice/connect-action"

    twiml = build_conversation_relay_twiml(
        websocket_url=ws_url,
        welcome_greeting=greeting,
        connect_action_url=connect_action_url,
        tts_provider=agent_cfg.get("tts_provider", settings.twilio_tts_provider),
        voice=agent_cfg.get("voice", settings.twilio_tts_voice),
        transcription_provider=agent_cfg.get(
            "transcription_provider", settings.twilio_transcription_provider
        ),
        speech_model=settings.twilio_speech_model,
        language=agent_cfg.get("language", settings.twilio_language),
    )
    return Response(content=twiml, media_type="application/xml")


@router.websocket("/api/v1/twilio/ws")
async def twilio_conversation_relay_ws(websocket: WebSocket):
    """Twilio Conversation Relay WebSocket handler following the exact JSON protocol."""
    await websocket.accept()
    orchestrator = GovZaOrchestrator()
    conversation_id: Optional[uuid.UUID] = None

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("Malformed JSON received on ConversationRelay WebSocket.")
                continue

            msg_type = msg.get("type")

            if msg_type == "setup":
                call_sid = msg.get("callSid")
                session_id = msg.get("sessionId")
                from_phone = msg.get("from")
                to_phone = msg.get("to")

                with SessionLocal() as db:
                    call = (
                        db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
                        if call_sid
                        else None
                    )
                    if call:
                        call.twilio_session_id = session_id
                        call.status = "in_progress"
                        call.current_agent_state = "listening"
                        conversation_id = call.conversation_id
                        conv = db.get(Conversation, conversation_id)
                        if conv and from_phone and not (conv.state_json or {}).get("caller_phone"):
                            _, norm, _ = _get_or_create_caller(db, from_phone)
                            if norm:
                                state = dict(conv.state_json or {})
                                state["caller_phone"] = norm
                                conv.state_json = state
                        db.commit()
                    else:
                        caller, norm, masked = _get_or_create_caller(db, from_phone)
                        conv = Conversation(
                            caller_id=caller.id if caller else None,
                            channel="twilio_voice",
                            status="active",
                            state_json={"caller_phone": norm} if norm else {},
                        )
                        db.add(conv)
                        db.flush()
                        call = Call(
                            conversation_id=conv.id,
                            twilio_call_sid=call_sid,
                            twilio_session_id=session_id,
                            from_number_masked=masked,
                            to_number=to_phone,
                            is_simulated=False,
                            status="in_progress",
                            current_agent_state="listening",
                        )
                        db.add(call)
                        db.commit()
                        conversation_id = conv.id

            elif msg_type == "prompt":
                voice_prompt = msg.get("voicePrompt", "")
                if not conversation_id:
                    continue

                with SessionLocal() as db:
                    conv = db.get(Conversation, conversation_id)
                    if not conv:
                        continue
                    call = db.scalar(
                        select(Call).where(Call.conversation_id == conversation_id)
                    )
                    if call:
                        call.current_agent_state = "thinking"
                        db.commit()

                    result = await orchestrator.process_user_turn(db, conv, voice_prompt)
                    if call:
                        call.current_agent_state = "speaking"
                        db.commit()

                # Stream sentences incrementally using Conversation Relay `text` frames
                sentences = [
                    s.strip()
                    for s in re.split(r"(?<=[.!?])\s+", result.reply_text.strip())
                    if s.strip()
                ] or [result.reply_text]

                for idx, chunk in enumerate(sentences):
                    is_last = idx == len(sentences) - 1
                    token_text = chunk if is_last else f"{chunk} "
                    await websocket.send_json(
                        {
                            "type": "text",
                            "token": token_text,
                            "last": is_last,
                        }
                    )

                if result.should_end_call:
                    await websocket.send_json(
                        {
                            "type": "end",
                            "handoffData": json.dumps(
                                result.handoff_data or {"reasonCode": "completed"}
                            ),
                        }
                    )

            elif msg_type == "interrupt":
                utterance = msg.get("utteranceUntilInterrupt", "")
                if conversation_id:
                    with SessionLocal() as db:
                        conv = db.get(Conversation, conversation_id)
                        if conv:
                            handle_interrupt(db, conv, utterance)

            elif msg_type == "dtmf":
                digit = str(msg.get("digit", ""))
                if conversation_id and digit:
                    synthetic_prompt = (
                        "I would like to request a human callback."
                        if digit == "0"
                        else "Please repeat that."
                        if digit == "#"
                        else f"Pressed keypad {digit}."
                    )
                    with SessionLocal() as db:
                        conv = db.get(Conversation, conversation_id)
                        if conv:
                            result = await orchestrator.process_user_turn(db, conv, synthetic_prompt)
                            await websocket.send_json(
                                {"type": "text", "token": result.reply_text, "last": True}
                            )

            elif msg_type == "error":
                logger.warning(
                    "Twilio ConversationRelay error event: code=%s desc=%s",
                    msg.get("code"),
                    msg.get("description"),
                )

    except WebSocketDisconnect:
        logger.info("ConversationRelay WebSocket disconnected for conversation=%s", conversation_id)
    finally:
        if conversation_id:
            with SessionLocal() as db:
                conv = db.get(Conversation, conversation_id)
                if conv:
                    finalize_conversation(db, conv)
                call = db.scalar(select(Call).where(Call.conversation_id == conversation_id))
                if call and call.status == "in_progress":
                    now = datetime.now(timezone.utc)
                    call.status = "completed"
                    call.ended_at = now
                    started = call.started_at
                    if started.tzinfo is None:
                        started = started.replace(tzinfo=timezone.utc)
                    call.duration_seconds = max(0, int((now - started).total_seconds()))
                    call.current_agent_state = "ended"
                    db.commit()


@router.post("/api/v1/twilio/voice/status")
async def twilio_voice_status(request: Request, db: Session = Depends(get_db)):
    """Twilio Call Status callback webhook."""
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    if not await verify_twilio_request(request, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    call_sid = params.get("CallSid")
    raw_status = params.get("CallStatus", "").lower()
    duration = params.get("CallDuration")

    if call_sid:
        call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
        if call:
            mapped = _STATUS_MAP.get(raw_status, raw_status or call.status)
            call.status = mapped
            if duration and duration.isdigit():
                call.duration_seconds = int(duration)
            if mapped in {"completed", "failed", "busy", "no_answer"}:
                call.ended_at = call.ended_at or datetime.now(timezone.utc)
                call.current_agent_state = "ended"
                conv = db.get(Conversation, call.conversation_id)
                if conv:
                    finalize_conversation(db, conv)
            db.commit()

    return {"ok": True}


@router.post("/api/v1/twilio/voice/connect-action")
async def twilio_connect_action(request: Request, db: Session = Depends(get_db)):
    """TwiML action callback invoked when <Connect><ConversationRelay> ends."""
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    if not await verify_twilio_request(request, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    call_sid = params.get("CallSid")
    if call_sid:
        call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
        if call:
            call.current_agent_state = "ended"
            conv = db.get(Conversation, call.conversation_id)
            if conv:
                finalize_conversation(db, conv)
            db.commit()

    return Response(
        content='<?xml version="1.0" encoding="UTF-8"?><Response><Hangup/></Response>',
        media_type="application/xml",
    )


@router.post("/api/v1/twilio/voice/fallback")
async def twilio_voice_fallback(request: Request, db: Session = Depends(get_db)):
    """Twilio Primary Handler Fails fallback webhook returning graceful TwiML."""
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    if not await verify_twilio_request(request, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    call_sid = params.get("CallSid")
    error_code = params.get("ErrorCode")
    error_url = params.get("ErrorUrl")
    logger.error(
        "Twilio voice fallback triggered: call_sid=%s error_code=%s error_url=%s",
        call_sid,
        error_code,
        error_url,
    )

    if call_sid:
        call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
        if call:
            call.status = "failed"
            call.disconnect_reason = f"fallback_triggered:{error_code or 'unknown'}"
            call.ended_at = call.ended_at or datetime.now(timezone.utc)
            call.current_agent_state = "failed"
            db.commit()

    return Response(content=build_voice_fallback_twiml(), media_type="application/xml")


@router.post("/api/v1/twilio/sms/incoming")
async def twilio_sms_incoming(request: Request):
    """Handle inbound SMS replies cleanly instead of leaving Twilio's default demo URL."""
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    if not await verify_twilio_request(request, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    settings = get_settings()
    body = (params.get("Body") or "").strip()
    logger.info("Inbound SMS received (length=%s)", len(body))

    reply_text = (
        "GovZa Voice is a voice-first guidance assistant for PACRA & ZRA services in Zambia. "
        f"Please call {settings.twilio_phone_number or 'our GovZa voice line'} for live guided help, "
        "or visit our website for verified service details."
    )
    return Response(content=build_sms_reply_twiml(reply_text), media_type="application/xml")


@router.post("/api/v1/twilio/sms/status")
async def twilio_sms_status(request: Request, db: Session = Depends(get_db)):
    """Twilio Programmable Messaging delivery-status callback webhook."""
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    if not await verify_twilio_request(request, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")

    message_sid = params.get("MessageSid") or params.get("SmsSid")
    msg_status = params.get("MessageStatus") or params.get("SmsStatus")
    error_code = params.get("ErrorCode")
    error_msg = params.get("ErrorMessage")

    if message_sid and msg_status:
        sms = db.scalar(select(SmsMessage).where(SmsMessage.twilio_message_sid == message_sid))
        if sms:
            sms.status = msg_status.lower()
            if error_code:
                sms.error_code = error_code
            if error_msg:
                sms.error_message = error_msg[:500]
            db.commit()

    return {"ok": True}


# --- Local Agent Simulator (Explicitly marked is_simulated=True) ---
@router.post("/api/v1/agent/simulate/start")
async def simulate_start(
    payload: SimulateStartRequest,
    _actor: User = Depends(require_permission("agent:test")),
    db: Session = Depends(get_db),
):
    """Start a clearly-marked local simulated conversation to test the agent without Twilio."""
    settings = get_settings()
    agent_cfg = _get_agent_cfg(db)
    greeting = agent_cfg.get("greeting") or settings.agent_default_greeting
    caller, norm, masked = _get_or_create_caller(db, payload.caller_phone)

    conv = Conversation(
        caller_id=caller.id if caller else None,
        channel="local_simulator",
        status="active",
        state_json={"caller_phone": norm} if norm else {},
    )
    db.add(conv)
    db.flush()

    call = Call(
        conversation_id=conv.id,
        twilio_call_sid=f"SIM-{uuid.uuid4().hex[:12]}",
        from_number_masked=masked,
        to_number="LOCAL_SIMULATOR",
        direction="inbound",
        is_simulated=True,
        status="in_progress",
        current_agent_state="greeting",
    )
    db.add(call)
    db.add(
        CallMessage(
            conversation_id=conv.id,
            role="assistant",
            content=greeting,
            spoken_content=greeting,
            sequence_number=1,
        )
    )
    db.commit()
    return {
        "conversation_id": str(conv.id),
        "call_id": str(call.id),
        "is_simulated": True,
        "greeting": greeting,
    }


@router.post("/api/v1/agent/simulate/turn")
async def simulate_turn(
    payload: SimulateTurnRequest,
    _actor: User = Depends(require_permission("agent:test")),
    db: Session = Depends(get_db),
):
    """Send a turn in a local simulator session."""
    conv = db.get(Conversation, uuid.UUID(payload.conversation_id))
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    result = await GovZaOrchestrator().process_user_turn(db, conv, payload.utterance)
    return {
        "conversation_id": str(conv.id),
        "reply": result.reply_text,
        "citations": result.citations,
        "tool_calls": result.tool_calls_executed,
        "should_end_call": result.should_end_call,
        "used_llm": result.used_llm,
        "is_simulated": True,
    }


@router.post("/api/v1/agent/simulate/interrupt")
async def simulate_interrupt(
    payload: SimulateInterruptRequest,
    _actor: User = Depends(require_permission("agent:test")),
    db: Session = Depends(get_db),
):
    """Simulate a barge-in interrupt truncation."""
    conv = db.get(Conversation, uuid.UUID(payload.conversation_id))
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    handle_interrupt(db, conv, payload.utterance_until_interrupt)
    return {"ok": True}


@router.post("/api/v1/agent/simulate/end")
async def simulate_end(
    payload: SimulateEndRequest,
    _actor: User = Depends(require_permission("agent:test")),
    db: Session = Depends(get_db),
):
    """End a local simulator session and generate summary."""
    conv = db.get(Conversation, uuid.UUID(payload.conversation_id))
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    summary = finalize_conversation(db, conv)
    call = db.scalar(select(Call).where(Call.conversation_id == conv.id))
    if call:
        now = datetime.now(timezone.utc)
        call.status = "completed"
        call.ended_at = now
        started = call.started_at
        if started.tzinfo is None:
            started = started.replace(tzinfo=timezone.utc)
        call.duration_seconds = max(0, int((now - started).total_seconds()))
        call.current_agent_state = "ended"
        db.commit()
    return {
        "conversation_id": str(conv.id),
        "summary": summary.summary_text,
        "resolution_status": summary.resolution_status,
        "identified_service_name": summary.identified_service_name,
    }
