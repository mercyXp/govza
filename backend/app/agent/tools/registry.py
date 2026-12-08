"""Eight validated backend tools invoked by the GovZa Voice AI agent."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import mask_phone_number, normalize_phone_number
from app.integrations.sms.twilio_sms import send_sms_via_twilio
from app.knowledge.retrieval import retrieve_knowledge
from app.models import (
    AgentToolExecution,
    CallbackRequest,
    CallerProfile,
    Conversation,
    GovernmentService,
    Institution,
    JourneyStep,
    ServiceJourney,
    SupportCase,
)

logger = logging.getLogger(__name__)


TOOL_DEFINITIONS: List[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "find_service",
            "description": "Find Zambian government services matching the caller's request.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Caller's need or keywords."},
                    "institution": {
                        "type": "string",
                        "description": "Optional institution code such as PACRA or ZRA.",
                    },
                    "service_category": {"type": "string", "description": "Optional category filter."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_service_requirements",
            "description": "Retrieve eligibility, required documents, steps, and verified source for a service.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service_id": {"type": "string", "description": "UUID or slug of the service."},
                },
                "required": ["service_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_official_fees",
            "description": "Retrieve official fee information and verification status for a service.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service_id": {"type": "string", "description": "UUID or slug of the service."},
                },
                "required": ["service_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_checklist",
            "description": "Create a personalized preparation checklist for the caller based on a service and their situation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service_id": {"type": "string", "description": "UUID or slug of the service."},
                    "caller_answers": {
                        "type": "object",
                        "description": "Key-value facts from the caller (e.g. entity_type, has_proposed_name, applicant_type).",
                    },
                },
                "required": ["service_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_sms",
            "description": "Send an SMS checklist or summary to the caller's confirmed phone number after explicit consent.",
            "parameters": {
                "type": "object",
                "properties": {
                    "phone_number": {"type": "string", "description": "Confirmed Zambia (+260) or E.164 phone number."},
                    "message": {"type": "string", "description": "Concise SMS checklist or guidance summary."},
                    "consent_granted": {"type": "boolean", "description": "Must be true only if caller explicitly consented."},
                },
                "required": ["phone_number", "message", "consent_granted"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_progress",
            "description": "Save the caller's progress through a government-service journey with consent.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service_id": {"type": "string", "description": "UUID or slug of the service."},
                    "completed_steps": {"type": "array", "items": {"type": "string"}},
                    "outstanding_steps": {"type": "array", "items": {"type": "string"}},
                    "consent_granted": {"type": "boolean"},
                },
                "required": ["service_id", "consent_granted"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_support_case",
            "description": "Create a support case when GovZa cannot safely resolve an issue or an official integration does not exist.",
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_category": {"type": "string"},
                    "summary": {"type": "string"},
                    "institution_code": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                    "caller_contact": {"type": "string"},
                },
                "required": ["issue_category", "summary"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_callback",
            "description": "Log a human callback request for staff review when human assistance is needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "phone_number": {"type": "string"},
                    "preferred_window": {"type": "string"},
                    "reason": {"type": "string"},
                    "consent_granted": {"type": "boolean"},
                },
                "required": ["phone_number", "preferred_window", "reason", "consent_granted"],
            },
        },
    },
]


def _resolve_service(db: Session, service_id_or_slug: str) -> Optional[GovernmentService]:
    stmt = (
        select(GovernmentService)
        .options(
            joinedload(GovernmentService.institution),
            joinedload(GovernmentService.requirements),
            joinedload(GovernmentService.documents),
            joinedload(GovernmentService.fees),
        )
        .where(GovernmentService.is_published.is_(True))
    )
    try:
        uid = uuid.UUID(str(service_id_or_slug))
        return db.scalar(stmt.where(GovernmentService.id == uid))
    except ValueError:
        return db.scalar(stmt.where(GovernmentService.slug == service_id_or_slug))


async def find_service(
    db: Session,
    *,
    query: str,
    institution: Optional[str] = None,
    service_category: Optional[str] = None,
) -> dict[str, Any]:
    """Find published government services matching query + optional institution/category."""
    stmt = (
        select(GovernmentService)
        .join(Institution)
        .options(joinedload(GovernmentService.institution))
        .where(GovernmentService.is_published.is_(True))
    )
    if institution:
        stmt = stmt.where(Institution.code == institution.upper())
    if service_category:
        stmt = stmt.where(GovernmentService.category.ilike(f"%{service_category}%"))

    services = db.scalars(stmt).all()
    import re
    _stop = {
        "the", "and", "for", "with", "how", "do", "to", "in", "of", "at", "my",
        "me", "is", "are", "can", "get", "what", "want", "need", "about", "on",
        "zambia", "please", "actually", "changed", "mind", "right", "now", "from",
    }
    q_words = {
        w for w in re.findall(r"[a-z0-9]{2,}", query.lower())
        if w not in _stop
    }
    q_low = query.lower()

    scored = []
    for svc in services:
        haystack = " ".join(
            [
                svc.name,
                svc.slug.replace("-", " "),
                svc.category,
                svc.description,
                svc.plain_language_summary or "",
                svc.institution.code,
                svc.institution.name,
            ]
        ).lower()
        hay_tokens = set(re.findall(r"[a-z0-9]{2,}", haystack))
        hits = len(q_words & hay_tokens)
        # Boost direct key phrases
        if "limited" in q_low and "company" in svc.slug:
            hits += 4
        if "business name" in q_low and "business-name-registration" == svc.slug:
            hits += 4
        if "tpin" in q_low and "tpin" in svc.slug:
            hits += 5
        if "tax" in q_low and svc.institution.code == "ZRA":
            hits += 2
        if "difference" in q_low and "vs" in svc.slug:
            hits += 4

        if hits >= 2 or (hits == 1 and any(k in q_words for k in {"tpin", "pacra", "zra", "vat", "paye", "company", "incorporate", "incorporation", "tax"})):
            confidence = min(0.99, round(0.35 + hits * 0.12, 2))
            scored.append((confidence, svc))

    scored.sort(key=lambda item: item[0], reverse=True)

    rag_hits = await retrieve_knowledge(db, query, institution_code=institution, top_k=3)

    return {
        "matches": [
            {
                "service_id": str(svc.id),
                "slug": svc.slug,
                "name": svc.name,
                "institution_code": svc.institution.code,
                "institution_name": svc.institution.name,
                "category": svc.category,
                "description": svc.plain_language_summary or svc.description,
                "confidence": conf,
                "verification_status": svc.verification_status,
                "official_website": svc.official_website,
            }
            for conf, svc in scored[:5]
        ],
        "knowledge_citations": [h.to_dict() for h in rag_hits],
    }


def get_service_requirements(db: Session, *, service_id: str) -> dict[str, Any]:
    """Return verified requirements, documents, steps, and official links for a service."""
    svc = _resolve_service(db, service_id)
    if not svc:
        return {"found": False, "error": "Service not found or not published."}

    return {
        "found": True,
        "service_id": str(svc.id),
        "slug": svc.slug,
        "name": svc.name,
        "institution": svc.institution.code,
        "eligibility": svc.eligibility,
        "estimated_processing_time": svc.estimated_processing_time,
        "procedure_summary": svc.procedure_summary,
        "requirements": [
            {
                "step_number": r.step_number,
                "title": r.title,
                "description": r.description,
                "is_mandatory": r.is_mandatory,
                "applies_to": r.applies_to,
                "source_url": r.source_url,
            }
            for r in svc.requirements
        ],
        "required_documents": [
            {
                "document_name": d.document_name,
                "description": d.description,
                "is_mandatory": d.is_mandatory,
                "applicable_condition": d.applicable_condition,
            }
            for d in svc.documents
        ],
        "official_website": svc.official_website,
        "official_application_link": svc.official_application_link,
        "verification_status": svc.verification_status,
        "last_verified_at": svc.last_verified_at.isoformat() if svc.last_verified_at else None,
        "notes_and_limitations": svc.notes_and_limitations,
    }


def get_official_fees(db: Session, *, service_id: str) -> dict[str, Any]:
    """Return official fees with explicit unverified fallback message."""
    svc = _resolve_service(db, service_id)
    if not svc:
        return {"found": False, "error": "Service not found or not published."}

    if not svc.fees:
        return {
            "found": True,
            "service_id": str(svc.id),
            "service_name": svc.name,
            "fees": [],
            "message": "Fee not currently verified. Please confirm with the relevant institution.",
            "official_website": svc.official_website,
        }

    formatted_fees = []
    has_unverified = False
    for fee in svc.fees:
        is_verified = fee.verification_status == "verified" and fee.amount is not None
        if not is_verified:
            has_unverified = True
        formatted_fees.append(
            {
                "fee_name": fee.fee_name,
                "fee_category": fee.fee_category,
                "amount": str(fee.amount) if is_verified else None,
                "currency": fee.currency,
                "is_variable": fee.is_variable,
                "verification_status": fee.verification_status,
                "display_text": (
                    f"{fee.currency} {fee.amount:,.2f}" + (" (starts from; varies by share capital)" if fee.is_variable else "")
                    if is_verified
                    else "Fee not currently verified. Please confirm with the relevant institution."
                ),
                "notes": fee.fee_notes,
                "source_url": fee.source_url,
                "last_verified_at": fee.last_verified_at.isoformat() if fee.last_verified_at else None,
            }
        )

    return {
        "found": True,
        "service_id": str(svc.id),
        "service_name": svc.name,
        "institution": svc.institution.code,
        "fees": formatted_fees,
        "has_unverified_fees": has_unverified,
        "official_website": svc.official_website,
    }


def generate_checklist(
    db: Session,
    *,
    service_id: str,
    caller_answers: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Build a personalized action checklist from verified service requirements and caller answers."""
    svc = _resolve_service(db, service_id)
    if not svc:
        return {"found": False, "error": "Service not found or not published."}

    answers = caller_answers or {}
    completed: List[str] = []
    outstanding: List[str] = []

    if answers.get("has_proposed_name") is True:
        completed.append("Selected proposed business/company name")
    elif "company" in svc.slug or "business-name" in svc.slug:
        outstanding.append("Prepare 2-3 proposed names for PACRA Name Clearance")

    for req in svc.requirements:
        item_label = f"Step {req.step_number}: {req.title} — {req.description}"
        if "Name Clearance" in req.title and answers.get("name_already_cleared") is True:
            completed.append(item_label)
        else:
            outstanding.append(item_label)

    doc_items = [
        f"{d.document_name}" + (f" ({d.applicable_condition})" if d.applicable_condition else "")
        for d in svc.documents
    ]

    fee_note = "Confirm current fees via official channel."
    verified_fees = [f for f in svc.fees if f.verification_status == "verified" and f.amount is not None]
    if verified_fees:
        fee_parts = [f"{f.fee_name}: {f.currency} {f.amount:,.2f}" for f in verified_fees]
        fee_note = "; ".join(fee_parts) + f". Verify latest tariff on {svc.official_website}."
    elif svc.fees:
        fee_note = "Fee not currently verified. Please confirm with the relevant institution."

    sms_lines = [
        f"GovZa: Your {svc.institution.code} {svc.name} checklist is ready.",
        "",
    ]
    for idx, step in enumerate(outstanding[:5], start=1):
        short_step = step.split(" — ")[0]
        sms_lines.append(f"{idx}. {short_step}")
    if doc_items:
        sms_lines.append("")
        sms_lines.append("Documents: " + ", ".join(doc_items[:4]))
    sms_lines.append(f"Fees: {fee_note}")
    if svc.official_website:
        sms_lines.append(f"Official info: {svc.official_website}")
    sms_lines.append("GovZa provides guidance and does not submit your application.")

    return {
        "found": True,
        "service_id": str(svc.id),
        "service_name": svc.name,
        "institution": svc.institution.code,
        "completed_items": completed,
        "outstanding_items": outstanding,
        "required_documents": doc_items,
        "fee_guidance": fee_note,
        "official_link": svc.official_website,
        "sms_preview": "\n".join(sms_lines),
    }


def save_progress(
    db: Session,
    *,
    conversation_id: Optional[uuid.UUID],
    caller_id: Optional[uuid.UUID],
    service_id: str,
    completed_steps: Optional[List[str]] = None,
    outstanding_steps: Optional[List[str]] = None,
    consent_granted: bool = False,
) -> dict[str, Any]:
    """Persist a caller's service journey and steps when consent is granted."""
    if not consent_granted:
        return {
            "saved": False,
            "error": "Caller consent is required before saving progress.",
        }

    svc = _resolve_service(db, service_id)
    if not svc:
        return {"saved": False, "error": "Service not found."}

    completed = completed_steps or []
    outstanding = outstanding_steps or [r.title for r in svc.requirements]

    journey = ServiceJourney(
        conversation_id=conversation_id,
        caller_id=caller_id,
        service_id=svc.id,
        status="completed" if (completed and not outstanding) else "in_progress",
        consent_granted=True,
        checklist_json={"completed": completed, "outstanding": outstanding},
        progress_summary=f"{len(completed)} completed, {len(outstanding)} remaining for {svc.name}.",
    )
    db.add(journey)
    db.flush()

    step_num = 1
    for title in completed:
        db.add(
            JourneyStep(
                journey_id=journey.id,
                step_number=step_num,
                title=title[:255],
                is_completed=True,
            )
        )
        step_num += 1
    for title in outstanding:
        db.add(
            JourneyStep(
                journey_id=journey.id,
                step_number=step_num,
                title=title[:255],
                is_completed=False,
            )
        )
        step_num += 1

    if conversation_id:
        conv = db.get(Conversation, conversation_id)
        if conv:
            conv.primary_service_id = svc.id

    if caller_id:
        caller = db.get(CallerProfile, caller_id)
        if caller:
            caller.progress_consent_granted = True

    db.commit()
    return {
        "saved": True,
        "journey_id": str(journey.id),
        "service_name": svc.name,
        "status": journey.status,
        "progress_summary": journey.progress_summary,
    }


def create_support_case(
    db: Session,
    *,
    conversation_id: Optional[uuid.UUID],
    issue_category: str,
    summary: str,
    institution_code: Optional[str] = None,
    priority: str = "medium",
    caller_contact: Optional[str] = None,
) -> dict[str, Any]:
    """Create a tracked support case for unresolved or escalated caller requests."""
    inst_id = None
    if institution_code:
        inst = db.scalar(select(Institution).where(Institution.code == institution_code.upper()))
        if inst:
            inst_id = inst.id

    normalized = normalize_phone_number(caller_contact) if caller_contact else None
    masked = mask_phone_number(normalized or caller_contact) if caller_contact else None
    case_num = f"GVZ-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"

    case = SupportCase(
        case_number=case_num,
        conversation_id=conversation_id,
        institution_id=inst_id,
        caller_contact_e164=normalized,
        caller_contact_masked=masked,
        issue_category=issue_category[:100],
        summary=summary,
        priority=priority if priority in {"low", "medium", "high", "urgent"} else "medium",
        status="open",
    )
    db.add(case)
    db.commit()
    return {
        "created": True,
        "case_id": str(case.id),
        "case_number": case.case_number,
        "status": case.status,
        "priority": case.priority,
    }


def request_callback(
    db: Session,
    *,
    conversation_id: Optional[uuid.UUID],
    phone_number: str,
    preferred_window: str,
    reason: str,
    consent_granted: bool,
) -> dict[str, Any]:
    """Log a callback request for human staff review (never claims automatic booking)."""
    if not consent_granted:
        return {"created": False, "error": "Caller consent is required to log a callback request."}

    normalized = normalize_phone_number(phone_number, default_region="ZM")
    if not normalized:
        return {"created": False, "error": "Valid Zambia (+260) or E.164 phone number is required."}

    req = CallbackRequest(
        conversation_id=conversation_id,
        phone_e164=normalized,
        phone_masked=mask_phone_number(normalized),
        preferred_window=preferred_window[:120],
        reason=reason,
        consent_granted=True,
        status="pending_staff_review",
    )
    db.add(req)
    db.commit()
    return {
        "created": True,
        "callback_request_id": str(req.id),
        "status": "pending_staff_review",
        "note": "Callback request logged for human staff review; a staff member will confirm availability.",
    }


async def execute_tool(
    db: Session,
    *,
    tool_name: str,
    arguments: dict[str, Any],
    conversation_id: Optional[uuid.UUID] = None,
    caller_id: Optional[uuid.UUID] = None,
) -> dict[str, Any]:
    """Dispatch a tool call, measure latency, and record AgentToolExecution."""
    started = time.perf_counter()
    status = "success"
    error_message: Optional[str] = None
    result: dict[str, Any] = {}

    try:
        if tool_name == "find_service":
            result = await find_service(
                db,
                query=str(arguments.get("query", "")),
                institution=arguments.get("institution"),
                service_category=arguments.get("service_category"),
            )
        elif tool_name == "get_service_requirements":
            result = get_service_requirements(
                db, service_id=str(arguments.get("service_id", ""))
            )
        elif tool_name == "get_official_fees":
            result = get_official_fees(
                db, service_id=str(arguments.get("service_id", ""))
            )
        elif tool_name == "generate_checklist":
            result = generate_checklist(
                db,
                service_id=str(arguments.get("service_id", "")),
                caller_answers=arguments.get("caller_answers"),
            )
        elif tool_name == "send_sms":
            result = send_sms_via_twilio(
                db,
                recipient_phone=str(arguments.get("phone_number", "")),
                body=str(arguments.get("message", "")),
                consent_granted=bool(arguments.get("consent_granted", False)),
                conversation_id=conversation_id,
                caller_id=caller_id,
            )
            if not result.get("sent") and result.get("status") == "consent_required":
                status = "denied"
        elif tool_name == "save_progress":
            result = save_progress(
                db,
                conversation_id=conversation_id,
                caller_id=caller_id,
                service_id=str(arguments.get("service_id", "")),
                completed_steps=arguments.get("completed_steps"),
                outstanding_steps=arguments.get("outstanding_steps"),
                consent_granted=bool(arguments.get("consent_granted", False)),
            )
            if not result.get("saved"):
                status = "denied"
        elif tool_name == "create_support_case":
            result = create_support_case(
                db,
                conversation_id=conversation_id,
                issue_category=str(arguments.get("issue_category", "general")),
                summary=str(arguments.get("summary", "")),
                institution_code=arguments.get("institution_code"),
                priority=str(arguments.get("priority", "medium")),
                caller_contact=arguments.get("caller_contact"),
            )
        elif tool_name == "request_callback":
            result = request_callback(
                db,
                conversation_id=conversation_id,
                phone_number=str(arguments.get("phone_number", "")),
                preferred_window=str(arguments.get("preferred_window", "Business hours")),
                reason=str(arguments.get("reason", "")),
                consent_granted=bool(arguments.get("consent_granted", False)),
            )
            if not result.get("created"):
                status = "denied"
        else:
            status = "error"
            error_message = f"Unknown tool: {tool_name}"
            result = {"error": error_message}
    except Exception as exc:
        logger.exception("Tool %s failed", tool_name)
        status = "error"
        error_message = str(exc)
        result = {"error": "Tool execution failed."}

    latency_ms = int((time.perf_counter() - started) * 1000)

    if conversation_id:
        safe_args = dict(arguments)
        if "phone_number" in safe_args and safe_args["phone_number"]:
            safe_args["phone_number"] = mask_phone_number(str(safe_args["phone_number"]))
        if "caller_contact" in safe_args and safe_args["caller_contact"]:
            safe_args["caller_contact"] = mask_phone_number(str(safe_args["caller_contact"]))

        db.add(
            AgentToolExecution(
                conversation_id=conversation_id,
                tool_name=tool_name,
                arguments_json=safe_args,
                result_json=result,
                status=status,
                error_message=error_message,
                latency_ms=latency_ms,
            )
        )
        db.commit()

    return result
