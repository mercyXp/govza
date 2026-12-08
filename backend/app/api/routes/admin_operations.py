"""Administrative operations routes: overview, live calls, call history, SMS, cases, analytics, settings."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import record_audit_log, require_permission
from app.core.config import get_settings
from app.core.security import mask_phone_number, normalize_phone_number
from app.db.session import get_db
from app.integrations.llm.provider import LLMProvider
from app.models import (
    AuditLog,
    Call,
    CallbackRequest,
    Conversation,
    GovernmentService,
    ServiceJourney,
    SmsMessage,
    SupportCase,
    SupportCaseNote,
    SystemSetting,
    User,
)
from app.schemas import (
    AgentSettingsUpdate,
    SupportCaseCreate,
    SupportCaseNoteCreate,
    SupportCaseUpdate,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin-operations"])


@router.get("/overview")
async def get_overview(
    _actor: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    total_calls = db.scalar(select(func.count(Call.id))) or 0
    calls_today = db.scalar(select(func.count(Call.id)).where(Call.started_at >= today_start)) or 0
    avg_duration = db.scalar(
        select(func.avg(Call.duration_seconds)).where(Call.duration_seconds.is_not(None))
    )
    total_convs = db.scalar(select(func.count(Conversation.id))) or 0
    resolved_convs = (
        db.scalar(select(func.count(Conversation.id)).where(Conversation.outcome_status == "resolved"))
        or 0
    )
    sms_sent = (
        db.scalar(
            select(func.count(SmsMessage.id)).where(SmsMessage.status.in_(["queued", "sent", "delivered"]))
        )
        or 0
    )
    unresolved_cases = (
        db.scalar(
            select(func.count(SupportCase.id)).where(
                SupportCase.status.in_(["open", "in_progress", "awaiting_information"])
            )
        )
        or 0
    )
    total_journeys = db.scalar(select(func.count(ServiceJourney.id))) or 0

    success_rate = round((resolved_convs / total_convs) * 100, 1) if total_convs > 0 else 0.0

    # Calls over last 7 days
    calls_by_day = []
    all_calls = db.scalars(
        select(Call).where(Call.started_at >= (today_start - timedelta(days=6)))
    ).all()
    for offset in range(6, -1, -1):
        day = (today_start - timedelta(days=offset)).date()
        count = sum(
            1 for c in all_calls if (c.started_at.date() if c.started_at else None) == day
        )
        calls_by_day.append({"date": day.isoformat(), "calls": count})

    # Top requested services
    svc_counts = db.execute(
        select(GovernmentService.name, func.count(Conversation.id))
        .join(Conversation, Conversation.primary_service_id == GovernmentService.id)
        .group_by(GovernmentService.name)
        .order_by(func.count(Conversation.id).desc())
        .limit(5)
    ).all()

    recent_calls = db.scalars(
        select(Call)
        .options(joinedload(Call.conversation))
        .order_by(Call.started_at.desc())
        .limit(5)
    ).all()

    recent_cases = db.scalars(
        select(SupportCase).order_by(SupportCase.created_at.desc()).limit(5)
    ).all()

    settings = get_settings()
    return {
        "kpis": {
            "total_calls": total_calls,
            "successful_conversations": resolved_convs,
            "calls_today": calls_today,
            "avg_call_duration_seconds": round(float(avg_duration), 1) if avg_duration else 0.0,
            "services_requested": total_journeys,
            "sms_messages_sent": sms_sent,
            "unresolved_cases": unresolved_cases,
            "agent_success_rate_pct": success_rate,
        },
        "charts": {
            "calls_over_time": calls_by_day,
            "most_requested_services": [
                {"service": row[0], "requests": row[1]} for row in svc_counts
            ],
        },
        "recent_conversations": [
            {
                "id": str(c.conversation_id),
                "call_id": str(c.id),
                "from_number_masked": c.from_number_masked,
                "status": c.status,
                "is_simulated": c.is_simulated,
                "intent": c.conversation.detected_intent if c.conversation else None,
                "started_at": c.started_at.isoformat(),
            }
            for c in recent_calls
        ],
        "recent_cases": [
            {
                "id": str(sc.id),
                "case_number": sc.case_number,
                "issue_category": sc.issue_category,
                "priority": sc.priority,
                "status": sc.status,
                "created_at": sc.created_at.isoformat(),
            }
            for sc in recent_cases
        ],
        "integrations": {
            "twilio_voice_configured": settings.twilio_voice_configured,
            "twilio_sms_configured": settings.twilio_sms_configured,
            "ai_configured": settings.ai_configured,
            "database_connected": True,
        },
    }


@router.get("/calls/live")
async def get_live_calls(
    _actor: User = Depends(require_permission("calls:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Call)
        .options(joinedload(Call.conversation))
        .where(Call.status.in_(["initiated", "ringing", "in_progress"]))
        .order_by(Call.started_at.desc())
    ).all()
    now = datetime.now(timezone.utc)
    result = []
    for c in rows:
        started = c.started_at
        if started.tzinfo is None:
            started = started.replace(tzinfo=timezone.utc)
        elapsed = max(0, int((now - started).total_seconds()))
        result.append(
            {
                "id": str(c.id),
                "conversation_id": str(c.conversation_id),
                "twilio_call_sid": c.twilio_call_sid,
                "from_number_masked": c.from_number_masked,
                "status": c.status,
                "is_simulated": c.is_simulated,
                "duration_seconds": elapsed,
                "current_intent": c.conversation.detected_intent if c.conversation else None,
                "agent_state": c.current_agent_state,
                "started_at": c.started_at.isoformat(),
            }
        )
    return result


@router.get("/calls")
async def list_call_history(
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    service_slug: Optional[str] = Query(default=None),
    _actor: User = Depends(require_permission("calls:read")),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Call)
        .join(Conversation)
        .options(
            joinedload(Call.conversation).joinedload(Conversation.summary),
        )
        .order_by(Call.started_at.desc())
    )
    if status:
        stmt = stmt.where(Call.status == status)
    if service_slug:
        stmt = stmt.where(Conversation.detected_intent == service_slug)

    calls = db.scalars(stmt.limit(100)).unique().all()
    items = []
    for c in calls:
        conv = c.conversation
        summary = conv.summary if conv else None
        if q:
            ql = q.lower()
            hay = f"{c.from_number_masked} {conv.detected_intent or ''} {summary.summary_text if summary else ''}".lower()
            if ql not in hay:
                continue
        items.append(
            {
                "id": str(c.id),
                "conversation_id": str(c.conversation_id),
                "twilio_call_sid": c.twilio_call_sid,
                "from_number_masked": c.from_number_masked,
                "status": c.status,
                "is_simulated": c.is_simulated,
                "duration_seconds": c.duration_seconds,
                "started_at": c.started_at.isoformat(),
                "ended_at": c.ended_at.isoformat() if c.ended_at else None,
                "detected_intent": conv.detected_intent if conv else None,
                "outcome_status": conv.outcome_status if conv else None,
                "summary_text": summary.summary_text if summary else None,
                "identified_service_name": summary.identified_service_name if summary else None,
            }
        )
    return items


@router.get("/calls/{conversation_id}")
async def get_call_detail(
    conversation_id: str,
    _actor: User = Depends(require_permission("calls:read")),
    db: Session = Depends(get_db),
):
    conv = db.scalar(
        select(Conversation)
        .options(
            joinedload(Conversation.calls),
            joinedload(Conversation.messages),
            joinedload(Conversation.summary),
            joinedload(Conversation.tool_executions),
        )
        .where(Conversation.id == uuid.UUID(conversation_id))
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    sms_list = db.scalars(
        select(SmsMessage).where(SmsMessage.conversation_id == conv.id).order_by(SmsMessage.created_at)
    ).all()
    journeys = db.scalars(
        select(ServiceJourney)
        .options(joinedload(ServiceJourney.steps))
        .where(ServiceJourney.conversation_id == conv.id)
    ).unique().all()

    call = conv.calls[0] if conv.calls else None
    return {
        "conversation_id": str(conv.id),
        "channel": conv.channel,
        "status": conv.status,
        "detected_intent": conv.detected_intent,
        "outcome_status": conv.outcome_status,
        "retrieved_sources": conv.retrieved_sources_json or [],
        "call": {
            "id": str(call.id),
            "twilio_call_sid": call.twilio_call_sid,
            "from_number_masked": call.from_number_masked,
            "status": call.status,
            "is_simulated": call.is_simulated,
            "duration_seconds": call.duration_seconds,
            "started_at": call.started_at.isoformat(),
            "ended_at": call.ended_at.isoformat() if call.ended_at else None,
        }
        if call
        else None,
        "summary": {
            "summary_text": conv.summary.summary_text,
            "identified_service_name": conv.summary.identified_service_name,
            "resolution_status": conv.summary.resolution_status,
            "next_steps": conv.summary.next_steps_json or [],
        }
        if conv.summary
        else None,
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "spoken_content": m.spoken_content,
                "was_interrupted": m.was_interrupted,
                "sequence_number": m.sequence_number,
                "citations": m.citations_json or [],
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ],
        "tool_executions": [
            {
                "id": str(t.id),
                "tool_name": t.tool_name,
                "arguments": t.arguments_json,
                "result": t.result_json,
                "status": t.status,
                "latency_ms": t.latency_ms,
                "created_at": t.created_at.isoformat(),
            }
            for t in conv.tool_executions
        ],
        "sms_messages": [
            {
                "id": str(s.id),
                "recipient_masked": s.recipient_masked,
                "status": s.status,
                "body": s.body,
                "twilio_message_sid": s.twilio_message_sid,
                "error_message": s.error_message,
                "created_at": s.created_at.isoformat(),
            }
            for s in sms_list
        ],
        "journeys": [
            {
                "id": str(j.id),
                "status": j.status,
                "progress_summary": j.progress_summary,
                "steps": [
                    {
                        "step_number": st.step_number,
                        "title": st.title,
                        "is_completed": st.is_completed,
                    }
                    for st in j.steps
                ],
            }
            for j in journeys
        ],
    }


@router.get("/sms")
async def list_sms_messages(
    _actor: User = Depends(require_permission("sms:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(SmsMessage).order_by(SmsMessage.created_at.desc()).limit(100)).all()
    return [
        {
            "id": str(s.id),
            "conversation_id": str(s.conversation_id) if s.conversation_id else None,
            "recipient_masked": s.recipient_masked,
            "body": s.body,
            "consent_granted": s.consent_granted,
            "twilio_message_sid": s.twilio_message_sid,
            "status": s.status,
            "error_code": s.error_code,
            "error_message": s.error_message,
            "sent_at": s.sent_at.isoformat() if s.sent_at else None,
            "created_at": s.created_at.isoformat(),
        }
        for s in rows
    ]


@router.get("/cases")
async def list_support_cases(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    q: Optional[str] = None,
    actor: User = Depends(require_permission("cases:read")),
    db: Session = Depends(get_db),
):
    stmt = (
        select(SupportCase)
        .options(joinedload(SupportCase.notes))
        .order_by(SupportCase.created_at.desc())
    )
    if actor.role and actor.role.name == "support_agent":
        stmt = stmt.where(
            (SupportCase.assigned_to_user_id == actor.id)
            | (SupportCase.assigned_to_user_id.is_(None))
        )
    if status:
        stmt = stmt.where(SupportCase.status == status)
    if priority:
        stmt = stmt.where(SupportCase.priority == priority)

    rows = db.scalars(stmt).unique().all()
    if q:
        ql = q.lower()
        rows = [
            r
            for r in rows
            if ql in r.case_number.lower()
            or ql in r.issue_category.lower()
            or ql in r.summary.lower()
        ]
    return [
        {
            "id": str(c.id),
            "case_number": c.case_number,
            "conversation_id": str(c.conversation_id) if c.conversation_id else None,
            "institution_id": str(c.institution_id) if c.institution_id else None,
            "assigned_to_user_id": str(c.assigned_to_user_id) if c.assigned_to_user_id else None,
            "caller_contact_masked": c.caller_contact_masked,
            "issue_category": c.issue_category,
            "summary": c.summary,
            "priority": c.priority,
            "status": c.status,
            "created_at": c.created_at.isoformat(),
            "notes": [
                {
                    "id": str(n.id),
                    "note_text": n.note_text,
                    "created_at": n.created_at.isoformat(),
                }
                for n in c.notes
            ],
        }
        for c in rows
    ]


@router.post("/cases", status_code=201)
async def create_support_case_admin(
    payload: SupportCaseCreate,
    request: Request,
    actor: User = Depends(require_permission("cases:write")),
    db: Session = Depends(get_db),
):
    norm = normalize_phone_number(payload.caller_contact) if payload.caller_contact else None
    case = SupportCase(
        case_number=f"GVZ-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}",
        institution_id=uuid.UUID(payload.institution_id) if payload.institution_id else None,
        caller_contact_e164=norm,
        caller_contact_masked=mask_phone_number(norm or payload.caller_contact) if payload.caller_contact else None,
        issue_category=payload.issue_category,
        summary=payload.summary,
        priority=payload.priority,
        status="open",
    )
    db.add(case)
    db.flush()
    record_audit_log(
        db, actor=actor, action="case.create", entity_type="support_case", entity_id=str(case.id), request=request
    )
    db.commit()
    return {"id": str(case.id), "case_number": case.case_number, "status": case.status}


@router.patch("/cases/{case_id}")
async def update_support_case(
    case_id: str,
    payload: SupportCaseUpdate,
    request: Request,
    actor: User = Depends(require_permission("cases:write")),
    db: Session = Depends(get_db),
):
    case = db.get(SupportCase, uuid.UUID(case_id))
    if not case:
        raise HTTPException(status_code=404, detail="Support case not found.")
    updates = payload.model_dump(exclude_unset=True)
    if "assigned_to_user_id" in updates:
        if actor.role and actor.role.name == "support_agent":
            raise HTTPException(status_code=403, detail="Only admins can reassign cases.")
        val = updates.pop("assigned_to_user_id")
        case.assigned_to_user_id = uuid.UUID(val) if val else None
    for field, val in updates.items():
        setattr(case, field, val)
    record_audit_log(
        db, actor=actor, action="case.update", entity_type="support_case", entity_id=str(case.id), details=payload.model_dump(exclude_unset=True), request=request
    )
    db.commit()
    return {"id": str(case.id), "status": case.status, "priority": case.priority}


@router.post("/cases/{case_id}/notes", status_code=201)
async def add_case_note(
    case_id: str,
    payload: SupportCaseNoteCreate,
    actor: User = Depends(require_permission("cases:write")),
    db: Session = Depends(get_db),
):
    case = db.get(SupportCase, uuid.UUID(case_id))
    if not case:
        raise HTTPException(status_code=404, detail="Support case not found.")
    note = SupportCaseNote(
        support_case_id=case.id,
        author_user_id=actor.id,
        note_text=payload.note_text,
    )
    db.add(note)
    db.commit()
    return {"id": str(note.id), "note_text": note.note_text, "created_at": note.created_at.isoformat()}


@router.get("/callbacks")
async def list_callbacks(
    _actor: User = Depends(require_permission("cases:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(CallbackRequest).order_by(CallbackRequest.created_at.desc())).all()
    return [
        {
            "id": str(r.id),
            "phone_masked": r.phone_masked,
            "preferred_window": r.preferred_window,
            "reason": r.reason,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/settings/agent")
async def get_agent_settings(
    _actor: User = Depends(require_permission("settings:read")),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == "agent_config"))
    return row.value_json if row else {}


@router.put("/settings/agent")
async def update_agent_settings(
    payload: AgentSettingsUpdate,
    request: Request,
    actor: User = Depends(require_permission("settings:write")),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == "agent_config"))
    if not row:
        row = SystemSetting(key="agent_config", value_json={})
        db.add(row)
        db.flush()

    updated = dict(row.value_json or {})
    for k, v in payload.model_dump(exclude_unset=True).items():
        updated[k] = v
    row.value_json = updated
    record_audit_log(
        db, actor=actor, action="settings.agent.update", entity_type="system_setting", entity_id=str(row.id), request=request
    )
    db.commit()
    return row.value_json


@router.get("/settings/system")
async def get_system_status(
    _actor: User = Depends(require_permission("settings:read")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    llm_health = await LLMProvider().health_check()
    return {
        "environment": settings.app_env,
        "database": {
            "dialect": "postgresql" if settings.is_postgres else "sqlite",
            "pgvector_enabled": settings.enable_pgvector,
        },
        "twilio": {
            "voice_configured": settings.twilio_voice_configured,
            "sms_configured": settings.twilio_sms_configured,
            "signature_validation": settings.twilio_validate_signature,
            "phone_number": settings.twilio_phone_number if settings.twilio_voice_configured else None,
            "websocket_url_configured": bool(settings.twilio_websocket_url),
        },
        "ai": llm_health,
        "retention_days": settings.data_retention_days,
    }


@router.get("/audit-logs")
async def list_audit_logs(
    _actor: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)).all()
    return [
        {
            "id": str(a.id),
            "actor_user_id": str(a.actor_user_id) if a.actor_user_id else None,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "details": a.details_json,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]
