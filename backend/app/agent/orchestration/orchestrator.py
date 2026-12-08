"""Multi-turn voice & chat conversation orchestrator with RAG, tool calling, and guardrails."""

from __future__ import annotations

import json
import logging
import re
import uuid
from dataclasses import dataclass, field
from typing import Any, List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.prompts.system_prompt import build_system_prompt
from app.agent.tools.registry import TOOL_DEFINITIONS, execute_tool
from app.core.logging import conversation_id_ctx
from app.core.security import normalize_phone_number
from app.integrations.llm.provider import LLMProvider
from app.knowledge.retrieval import retrieve_knowledge
from app.models import (
    AgentToolExecution,
    CallMessage,
    CallSummary,
    Conversation,
    GovernmentService,
    ServiceJourney,
    SystemSetting,
)

logger = logging.getLogger(__name__)

_NON_ENGLISH_MARKERS = {
    "bemba": ["mulishani", "shani", "ulecita", "ndecita", "icibemba", "bemba"],
    "nyanja": ["muli bwanji", "bwanji", "chinyanja", "nyanja", "zoona", "ndifuna"],
    "tonga": ["mwabuka", "buti", "chitonga", "tonga"],
    "lozi": ["muzuha", "cani", "silozi", "lozi"],
}


@dataclass
class AgentTurnResult:
    reply_text: str
    citations: List[dict[str, Any]] = field(default_factory=list)
    tool_calls_executed: List[dict[str, Any]] = field(default_factory=list)
    should_end_call: bool = False
    handoff_data: Optional[dict[str, Any]] = None
    used_llm: bool = False


def _get_agent_settings(db: Session) -> dict[str, Any]:
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == "agent_config"))
    return row.value_json if row else {}


def _detect_unsupported_language(text: str) -> Optional[str]:
    low = text.lower()
    for lang, markers in _NON_ENGLISH_MARKERS.items():
        if any(re.search(rf"\b{re.escape(m)}\b", low) for m in markers):
            return lang.capitalize()
        if f"in {lang}" in low or f"speak {lang}" in low:
            return lang.capitalize()
    return None


def _contains_sensitive_credential_disclosure(text: str) -> bool:
    low = text.lower()
    return any(
        kw in low
        for kw in ["my pin is", "my otp is", "my password is", "cvv is", "bank pin"]
    )


def _merge_citations(existing: Optional[List[dict[str, Any]]], new_hits: List[dict[str, Any]]) -> List[dict[str, Any]]:
    seen = {c.get("chunk_id") for c in (existing or []) if c.get("chunk_id")}
    merged = list(existing or [])
    for hit in new_hits:
        cid = hit.get("chunk_id")
        if cid not in seen:
            seen.add(cid)
            merged.append(hit)
    return merged


class GovZaOrchestrator:
    """Stateful orchestrator for GovZa Voice calls and local test sessions."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm = llm_provider

    async def process_user_turn(
        self,
        db: Session,
        conversation: Conversation,
        user_text: str,
    ) -> AgentTurnResult:
        """Process one caller utterance, invoke tools/RAG, persist messages, and return reply."""
        token = conversation_id_ctx.set(str(conversation.id))
        try:
            cleaned_input = (user_text or "").strip()
            if not cleaned_input:
                return AgentTurnResult(
                    reply_text=(
                        "I didn't quite catch that. Could you please tell me again what "
                        "government service you need help with today?"
                    )
                )

            # Persist user message
            next_seq = (
                max((m.sequence_number for m in conversation.messages), default=0) + 1
            )
            user_msg = CallMessage(
                conversation_id=conversation.id,
                role="user",
                content=cleaned_input,
                sequence_number=next_seq,
            )
            db.add(user_msg)
            conversation.turn_count = (conversation.turn_count or 0) + 1
            db.flush()

            # Check sensitive credential guardrail
            if _contains_sensitive_credential_disclosure(cleaned_input):
                reply = (
                    "For your security, please do not share passwords, banking PINs, or OTP codes "
                    "on this phone call. I never need those details. Let's continue with general "
                    "guidance on the government service you need."
                )
                return self._save_assistant_reply(db, conversation, reply, [], [], used_llm=False)

            # Check unsupported language request
            lang_req = _detect_unsupported_language(cleaned_input)
            if lang_req:
                reply = (
                    f"Thank you. Full voice support for {lang_req} is still being developed, so I can "
                    "only assist reliably in English right now. Would you like me to continue in simple English?"
                )
                return self._save_assistant_reply(db, conversation, reply, [], [], used_llm=False)

            # Retrieve RAG context
            rag_hits = await retrieve_knowledge(db, cleaned_input, top_k=4)
            citations = [h.to_dict() for h in rag_hits]
            conversation.retrieved_sources_json = _merge_citations(
                conversation.retrieved_sources_json, citations
            )

            agent_cfg = _get_agent_settings(db)
            max_turns = int(agent_cfg.get("max_turns") or 30)
            if conversation.turn_count >= max_turns:
                reply = (
                    "We have reached the maximum length for this single call session. "
                    "Please check your SMS checklist or call back anytime if you need more help. Goodbye!"
                )
                return self._save_assistant_reply(
                    db, conversation, reply, citations, [], should_end_call=True, used_llm=False
                )

            llm = self.llm or LLMProvider(
                provider=agent_cfg.get("ai_provider"),
                model=agent_cfg.get("ai_model"),
            )

            if llm.is_configured:
                llm_result = await self._run_llm_loop(
                    db, conversation, cleaned_input, citations, agent_cfg, llm
                )
                if llm_result is not None:
                    return self._save_assistant_reply(
                        db,
                        conversation,
                        llm_result.reply_text,
                        citations,
                        llm_result.tool_calls_executed,
                        should_end_call=llm_result.should_end_call,
                        handoff_data=llm_result.handoff_data,
                        used_llm=True,
                    )

            # Grounded deterministic tool-driven fallback when LLM is unconfigured or unavailable
            fallback = await self._run_grounded_fallback(db, conversation, cleaned_input)
            merged_citations = _merge_citations(citations, fallback.citations)
            conversation.retrieved_sources_json = _merge_citations(
                conversation.retrieved_sources_json, merged_citations
            )
            return self._save_assistant_reply(
                db,
                conversation,
                fallback.reply_text,
                merged_citations,
                fallback.tool_calls_executed,
                should_end_call=fallback.should_end_call,
                handoff_data=fallback.handoff_data,
                used_llm=False,
            )
        finally:
            conversation_id_ctx.reset(token)

    def _save_assistant_reply(
        self,
        db: Session,
        conversation: Conversation,
        reply_text: str,
        citations: List[dict[str, Any]],
        tool_calls_executed: List[dict[str, Any]],
        *,
        should_end_call: bool = False,
        handoff_data: Optional[dict[str, Any]] = None,
        used_llm: bool = False,
    ) -> AgentTurnResult:
        next_seq = (
            max((m.sequence_number for m in conversation.messages), default=0) + 1
        )
        assistant_msg = CallMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=reply_text,
            spoken_content=reply_text,
            sequence_number=next_seq,
            citations_json=citations or None,
        )
        db.add(assistant_msg)
        db.commit()
        return AgentTurnResult(
            reply_text=reply_text,
            citations=citations,
            tool_calls_executed=tool_calls_executed,
            should_end_call=should_end_call,
            handoff_data=handoff_data,
            used_llm=used_llm,
        )

    async def _run_llm_loop(
        self,
        db: Session,
        conversation: Conversation,
        user_text: str,
        citations: List[dict[str, Any]],
        agent_cfg: dict[str, Any],
        llm: LLMProvider,
    ) -> Optional[AgentTurnResult]:
        system_prompt = build_system_prompt(agent_cfg.get("custom_instructions"))
        if citations:
            rag_context = "\n\n".join(
                f"[Source: {c['title']} | {c.get('source_url') or 'internal'} | status={c['verification_status']}]\n{c['content']}"
                for c in citations
            )
            system_prompt += f"\n\nRETRIEVED KNOWLEDGE CONTEXT:\n{rag_context}"

        messages: List[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for m in conversation.messages[-16:]:
            if m.role in {"user", "assistant"}:
                content = m.spoken_content if (m.was_interrupted and m.spoken_content is not None) else m.content
                messages.append({"role": m.role, "content": content})

        if not messages or messages[-1].get("content") != user_text:
            messages.append({"role": "user", "content": user_text})

        executed_tools: List[dict[str, Any]] = []
        caller_id = conversation.caller_id

        for _ in range(4):
            resp = await llm.complete(messages, tools=TOOL_DEFINITIONS)
            if resp is None:
                return None

            if not resp.tool_calls:
                return AgentTurnResult(
                    reply_text=resp.content.strip()
                    or "Could you please tell me a little more about what you need?",
                    tool_calls_executed=executed_tools,
                    used_llm=True,
                )

            assistant_tool_msg: dict[str, Any] = {
                "role": "assistant",
                "content": resp.content or None,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.name,
                            "arguments": json.dumps(tc.arguments),
                        },
                    }
                    for tc in resp.tool_calls
                ],
            }
            messages.append(assistant_tool_msg)

            for tc in resp.tool_calls:
                result = await execute_tool(
                    db,
                    tool_name=tc.name,
                    arguments=tc.arguments,
                    conversation_id=conversation.id,
                    caller_id=caller_id,
                )
                executed_tools.append({"tool": tc.name, "result": result})
                if tc.name == "find_service" and result.get("matches"):
                    top = result["matches"][0]
                    try:
                        conversation.primary_service_id = uuid.UUID(top["service_id"])
                        conversation.detected_intent = top["slug"]
                    except Exception:
                        pass
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    }
                )

        return AgentTurnResult(
            reply_text="I have gathered those details for you. How would you like to proceed?",
            tool_calls_executed=executed_tools,
            used_llm=True,
        )

    async def _run_grounded_fallback(
        self,
        db: Session,
        conversation: Conversation,
        user_text: str,
    ) -> AgentTurnResult:
        """
        Deterministic, tool-backed conversational engine used when no LLM API key is configured.
        Executes real backend tools and enforces every safety & verification guardrail.
        """
        low = user_text.lower()
        state: dict[str, Any] = dict(conversation.state_json or {})
        executed_tools: List[dict[str, Any]] = []
        extra_citations: List[dict[str, Any]] = []
        caller_id = conversation.caller_id

        def _update_state(**kwargs):
            state.update(kwargs)
            conversation.state_json = state

        # 1. End call intent
        if any(p in low for p in ["goodbye", "bye", "that's all", "thats all", "end the call", "hang up"]):
            _update_state(stage="ended")
            return AgentTurnResult(
                reply_text=(
                    "Thank you for calling GovZa. Remember to verify official details on pacra.org.zm "
                    "or zra.org.zm before paying any fees. Have a wonderful day!"
                ),
                tool_calls_executed=executed_tools,
                should_end_call=True,
            )

        # 2. Honest boundary: caller asks GovZa to submit application / pay / check status
        if any(
            p in low
            for p in [
                "submit my application",
                "submit it for me",
                "apply for me",
                "register it for me",
                "check my application status",
                "status of my application",
                "pay the fee",
            ]
        ):
            case_res = await execute_tool(
                db,
                tool_name="create_support_case",
                arguments={
                    "issue_category": "official_submission_unavailable",
                    "summary": f"Caller requested direct submission/status action: {user_text}",
                    "priority": "low",
                },
                conversation_id=conversation.id,
                caller_id=caller_id,
            )
            executed_tools.append({"tool": "create_support_case", "result": case_res})
            return AgentTurnResult(
                reply_text=(
                    "I want to be completely clear: GovZa is an independent guidance assistant, so I cannot "
                    "submit applications, check official application status, or process government payments "
                    "with PACRA or ZRA. I can guide you step by step, send you a preparation checklist by SMS, "
                    "or log a support case—I've noted reference "
                    f"{case_res.get('case_number', '')} if you'd like follow-up guidance."
                ),
                tool_calls_executed=executed_tools,
            )

        # 3. Repeat or simplify requests
        if any(p in low for p in ["repeat", "say that again", "didn't hear", "didnt hear"]):
            last_assistant = next(
                (m for m in reversed(conversation.messages) if m.role == "assistant"), None
            )
            if last_assistant:
                return AgentTurnResult(
                    reply_text=f"Of course, let me repeat that clearly. {last_assistant.content}",
                    tool_calls_executed=executed_tools,
                )

        if any(p in low for p in ["simpler", "simple english", "slow down", "easier", "plain english"]):
            svc_slug = state.get("service_slug")
            if svc_slug:
                svc = db.scalar(select(GovernmentService).where(GovernmentService.slug == svc_slug))
                if svc and svc.plain_language_summary:
                    return AgentTurnResult(
                        reply_text=(
                            f"Sure, in simple terms: {svc.plain_language_summary} "
                            "Would you like me to send a short checklist of the steps to your phone by SMS?"
                        ),
                        tool_calls_executed=executed_tools,
                    )
            return AgentTurnResult(
                reply_text=(
                    "Certainly, I'll keep it very simple. Tell me whether you want help registering "
                    "a business with PACRA or getting a tax number with ZRA, and we'll go one step at a time."
                ),
                tool_calls_executed=executed_tools,
            )

        # 4. SMS consent / phone confirmation flow
        if state.get("awaiting_sms_consent"):
            if any(w in low for w in ["no", "don't", "do not", "nope", "not now", "refuse"]):
                _update_state(awaiting_sms_consent=False, sms_consent=False)
                return AgentTurnResult(
                    reply_text=(
                        "No problem at all—I will not send an SMS without your permission. "
                        "Is there anything else you'd like me to clarify about the steps or documents?"
                    ),
                    tool_calls_executed=executed_tools,
                )

            extracted_phone = self._extract_phone(user_text)
            if any(w in low for w in ["yes", "sure", "okay", "ok", "please", "send it"]) or extracted_phone:
                phone = extracted_phone or state.get("caller_phone")
                if not phone:
                    _update_state(awaiting_sms_consent=False, awaiting_phone_number=True, sms_consent=True)
                    return AgentTurnResult(
                        reply_text=(
                            "Thank you. Please tell me the Zambian mobile number where I should send your checklist, "
                            "starting with 09, 07, or +260."
                        ),
                        tool_calls_executed=executed_tools,
                    )
                if not extracted_phone and state.get("caller_phone") and not state.get("phone_confirmed"):
                    _update_state(awaiting_sms_consent=False, awaiting_phone_confirmation=True, sms_consent=True)
                    return AgentTurnResult(
                        reply_text=(
                            f"I see you are calling from {phone}. Should I send the SMS checklist to this number, "
                            "or would you prefer a different number?"
                        ),
                        tool_calls_executed=executed_tools,
                    )
                return await self._complete_checklist_sms_and_save(
                    db, conversation, state, phone, executed_tools
                )

        if state.get("awaiting_phone_confirmation") or state.get("awaiting_phone_number"):
            if any(w in low for w in ["no", "cancel", "don't", "stop"]):
                _update_state(awaiting_phone_confirmation=False, awaiting_phone_number=False, sms_consent=False)
                return AgentTurnResult(
                    reply_text="Understood, I won't send any SMS. How else can I assist you today?",
                    tool_calls_executed=executed_tools,
                )
            extracted = self._extract_phone(user_text)
            if extracted:
                return await self._complete_checklist_sms_and_save(
                    db, conversation, state, extracted, executed_tools
                )
            if state.get("awaiting_phone_confirmation") and any(
                w in low for w in ["yes", "this number", "same", "okay", "ok", "correct"]
            ):
                phone = state.get("caller_phone")
                if phone:
                    return await self._complete_checklist_sms_and_save(
                        db, conversation, state, phone, executed_tools
                    )
            return AgentTurnResult(
                reply_text=(
                    "I didn't recognize a valid phone number. Please provide a Zambian number like 0977123456 or +260977123456."
                ),
                tool_calls_executed=executed_tools,
            )

        # 5. Requesting SMS explicitly at any point
        if any(p in low for p in ["send me", "sms", "text message", "send the checklist", "send requirements"]):
            svc_slug = state.get("service_slug")
            if not svc_slug:
                svc_slug = "company-incorporation" if "company" in low else ("tpin-registration" if "tpin" in low else "business-name-registration")
                _update_state(service_slug=svc_slug)
            extracted = self._extract_phone(user_text)
            if extracted:
                _update_state(sms_consent=True, phone_confirmed=True)
                return await self._complete_checklist_sms_and_save(
                    db, conversation, state, extracted, executed_tools
                )
            _update_state(awaiting_sms_consent=True)
            return AgentTurnResult(
                reply_text=(
                    "I can generate your personalized checklist and send it by SMS. "
                    "Do I have your permission to send that SMS, and which phone number should I use?"
                ),
                tool_calls_executed=executed_tools,
            )

        # 6. Callback / human help request
        if any(p in low for p in ["human", "callback", "call me back", "speak to someone", "agent"]):
            phone = self._extract_phone(user_text) or state.get("caller_phone")
            if phone:
                cb_res = await execute_tool(
                    db,
                    tool_name="request_callback",
                    arguments={
                        "phone_number": phone,
                        "preferred_window": "Business hours (08:00-17:00 CAT)",
                        "reason": user_text,
                        "consent_granted": True,
                    },
                    conversation_id=conversation.id,
                    caller_id=caller_id,
                )
                executed_tools.append({"tool": "request_callback", "result": cb_res})
                return AgentTurnResult(
                    reply_text=(
                        "I've logged a callback request for our support team to review. "
                        "Please note a staff member will review and confirm availability rather than this being an automated booking."
                    ),
                    tool_calls_executed=executed_tools,
                )
            return AgentTurnResult(
                reply_text="I can log a callback request for staff review. Could you share the phone number you'd like to be reached on and confirm you consent?",
                tool_calls_executed=executed_tools,
            )

        # 7. Clarifying business type when caller says "start a business" / "register a business" broadly
        is_generic_business = (
            ("business" in low or "start" in low)
            and "limited" not in low
            and "company" not in low
            and "business name" not in low
            and "sole" not in low
            and "tpin" not in low
            and "tax" not in low
            and not state.get("clarified_business_type")
        )
        if is_generic_business:
            find_res = await execute_tool(
                db,
                tool_name="find_service",
                arguments={"query": user_text, "institution": "PACRA"},
                conversation_id=conversation.id,
                caller_id=caller_id,
            )
            executed_tools.append({"tool": "find_service", "result": find_res})
            _update_state(clarifying_business_type=True)
            return AgentTurnResult(
                reply_text=(
                    "I can help you with business registration through PACRA. First, are you looking to "
                    "register a simpler Business Name for a sole proprietorship or partnership, or incorporate "
                    "a Private Limited Company? If you're unsure, I can explain the difference."
                ),
                citations=find_res.get("knowledge_citations", []),
                tool_calls_executed=executed_tools,
            )

        # 8. Caller responds to business type clarification or asks about difference
        if any(p in low for p in ["difference", "compare", "which one", "vs"]):
            find_res = await execute_tool(
                db,
                tool_name="find_service",
                arguments={"query": "difference business name limited company", "institution": "PACRA"},
                conversation_id=conversation.id,
                caller_id=caller_id,
            )
            executed_tools.append({"tool": "find_service", "result": find_res})
            return AgentTurnResult(
                reply_text=(
                    "A Business Name is best for a sole trader or partnership—it's quicker and simpler, "
                    "though the owner remains personally liable. A Private Limited Company creates a separate "
                    "legal entity that protects personal assets with limited liability, and requires directors, "
                    "shareholders, and share capital. Which option fits what you want to start?"
                ),
                citations=find_res.get("knowledge_citations", []),
                tool_calls_executed=executed_tools,
            )

        # 9. Proposed name follow-up inside company incorporation journey
        if state.get("awaiting_proposed_name"):
            has_name = any(w in low for w in ["yes", "i do", "already", "have one"])
            _update_state(awaiting_proposed_name=False, has_proposed_name=has_name)
            svc_slug = state.get("service_slug", "company-incorporation")
            req_res = await execute_tool(
                db,
                tool_name="get_service_requirements",
                arguments={"service_id": svc_slug},
                conversation_id=conversation.id,
                caller_id=caller_id,
            )
            executed_tools.append({"tool": "get_service_requirements", "result": req_res})
            steps_text = (
                "Here are the main steps with PACRA: First, run Name Clearance using Companies Form 1. "
                "Next, prepare director and shareholder IDs (NRCs or passports), a Zambian registered office "
                "address, and share capital details, then submit Companies Form 3 online at pacra.org.zm."
            )
            if not has_name:
                steps_text = "No problem—you'll want to pick two or three proposed names first. " + steps_text
            _update_state(awaiting_sms_consent=True)
            return AgentTurnResult(
                reply_text=(
                    f"{steps_text} Would you like me to check the official fees or send you a personalized "
                    "checklist by SMS?"
                ),
                tool_calls_executed=executed_tools,
            )

        # 10. Fees inquiry
        if any(w in low for w in ["fee", "fees", "cost", "how much", "money", "price", "tariff"]):
            svc_slug = state.get("service_slug")
            if not svc_slug:
                if "business name" in low:
                    svc_slug = "business-name-registration"
                elif "tpin" in low or "tax" in low:
                    svc_slug = "tpin-registration"
                elif "company" in low or "limited" in low:
                    svc_slug = "company-incorporation"
            if svc_slug:
                fee_res = await execute_tool(
                    db,
                    tool_name="get_official_fees",
                    arguments={"service_id": svc_slug},
                    conversation_id=conversation.id,
                    caller_id=caller_id,
                )
                executed_tools.append({"tool": "get_official_fees", "result": fee_res})
                fees = fee_res.get("fees", [])
                if not fees or fee_res.get("has_unverified_fees"):
                    unverified_msg = (
                        "Some or all fees for this service are not currently verified in our system. "
                        "Please confirm the exact current tariff directly with "
                        f"{fee_res.get('institution', 'the relevant institution')} at "
                        f"{fee_res.get('official_website', 'their official portal')}."
                    )
                    return AgentTurnResult(reply_text=unverified_msg, tool_calls_executed=executed_tools)
                parts = [f"{f['fee_name']}: {f['display_text']}" for f in fees]
                _update_state(awaiting_sms_consent=True)
                return AgentTurnResult(
                    reply_text=(
                        f"According to verified {fee_res.get('institution')} records: "
                        + "; ".join(parts)
                        + ". Please confirm the final total on the official portal before payment. "
                        "Would you like me to send your personalized checklist by SMS?"
                    ),
                    tool_calls_executed=executed_tools,
                )

        # 11. Match specific service (PACRA / ZRA)
        find_res = await execute_tool(
            db,
            tool_name="find_service",
            arguments={"query": user_text},
            conversation_id=conversation.id,
            caller_id=caller_id,
        )
        executed_tools.append({"tool": "find_service", "result": find_res})
        extra_citations.extend(find_res.get("knowledge_citations", []))

        matches = find_res.get("matches", [])
        if not matches:
            case_res = await execute_tool(
                db,
                tool_name="create_support_case",
                arguments={
                    "issue_category": "outside_knowledge_base",
                    "summary": f"Caller asked outside current PACRA/ZRA scope: {user_text}",
                    "priority": "low",
                },
                conversation_id=conversation.id,
                caller_id=caller_id,
            )
            executed_tools.append({"tool": "create_support_case", "result": case_res})
            return AgentTurnResult(
                reply_text=(
                    "I'm currently focused on PACRA business registration and ZRA tax services, so I don't have "
                    "verified details for that request in my knowledge base. I've logged support case "
                    f"{case_res.get('case_number', '')} for review. Would you like help with PACRA or ZRA, "
                    "or would you like to request a callback?"
                ),
                citations=extra_citations,
                tool_calls_executed=executed_tools,
            )

        top = matches[0]
        svc_slug = top["slug"]
        if state.get("service_slug") != svc_slug:
            _update_state(
                awaiting_sms_consent=False,
                awaiting_phone_confirmation=False,
                awaiting_phone_number=False,
                asked_proposed_name=False,
                awaiting_proposed_name=False,
            )
        _update_state(
            service_slug=svc_slug,
            service_id=top["service_id"],
            clarified_business_type=True,
        )
        try:
            conversation.primary_service_id = uuid.UUID(top["service_id"])
            conversation.detected_intent = svc_slug
        except Exception:
            pass

        req_res = await execute_tool(
            db,
            tool_name="get_service_requirements",
            arguments={"service_id": svc_slug},
            conversation_id=conversation.id,
            caller_id=caller_id,
        )
        executed_tools.append({"tool": "get_service_requirements", "result": req_res})

        if svc_slug == "company-incorporation" and not state.get("asked_proposed_name"):
            _update_state(asked_proposed_name=True, awaiting_proposed_name=True)
            return AgentTurnResult(
                reply_text=(
                    "Great, I can guide you through incorporating a Private Limited Company with PACRA. "
                    "First, do you already have a proposed company name in mind?"
                ),
                citations=extra_citations,
                tool_calls_executed=executed_tools,
            )

        docs = [d["document_name"] for d in req_res.get("required_documents", [])[:4]]
        docs_str = ", ".join(docs) if docs else "valid identification and application details"
        _update_state(awaiting_sms_consent=True)
        return AgentTurnResult(
            reply_text=(
                f"For {top['name']} with {top['institution_code']}: {req_res.get('procedure_summary', top['description'])} "
                f"Key documents include: {docs_str}. "
                "Would you like me to send you a personalized checklist by SMS?"
            ),
            citations=extra_citations,
            tool_calls_executed=executed_tools,
        )

    async def _complete_checklist_sms_and_save(
        self,
        db: Session,
        conversation: Conversation,
        state: dict[str, Any],
        phone: str,
        executed_tools: List[dict[str, Any]],
    ) -> AgentTurnResult:
        svc_slug = state.get("service_slug", "company-incorporation")
        checklist_res = await execute_tool(
            db,
            tool_name="generate_checklist",
            arguments={
                "service_id": svc_slug,
                "caller_answers": {
                    "has_proposed_name": state.get("has_proposed_name", False),
                },
            },
            conversation_id=conversation.id,
            caller_id=conversation.caller_id,
        )
        executed_tools.append({"tool": "generate_checklist", "result": checklist_res})

        sms_body = checklist_res.get("sms_preview") or f"GovZa guidance for {svc_slug}."
        sms_res = await execute_tool(
            db,
            tool_name="send_sms",
            arguments={
                "phone_number": phone,
                "message": sms_body,
                "consent_granted": True,
            },
            conversation_id=conversation.id,
            caller_id=conversation.caller_id,
        )
        executed_tools.append({"tool": "send_sms", "result": sms_res})

        save_res = await execute_tool(
            db,
            tool_name="save_progress",
            arguments={
                "service_id": svc_slug,
                "completed_steps": checklist_res.get("completed_items", []),
                "outstanding_steps": checklist_res.get("outstanding_items", []),
                "consent_granted": True,
            },
            conversation_id=conversation.id,
            caller_id=conversation.caller_id,
        )
        executed_tools.append({"tool": "save_progress", "result": save_res})

        state.update(
            {
                "awaiting_sms_consent": False,
                "awaiting_phone_confirmation": False,
                "awaiting_phone_number": False,
                "sms_consent": True,
                "phone_confirmed": True,
            }
        )
        conversation.state_json = state

        if sms_res.get("sent"):
            reply = (
                f"Done! I've sent your personalized {checklist_res.get('service_name')} checklist by SMS "
                f"to {sms_res.get('recipient_masked')} and saved your progress so you know your next steps. "
                "Do you have any other questions?"
            )
        else:
            reply = (
                f"I've generated your {checklist_res.get('service_name')} checklist and saved your progress. "
                "However, live SMS delivery is not currently available because Twilio SMS credentials are not configured "
                "in this environment. Let me read the key steps aloud if you'd like!"
            )

        return AgentTurnResult(reply_text=reply, tool_calls_executed=executed_tools)

    @staticmethod
    def _extract_phone(text: str) -> Optional[str]:
        candidates = re.findall(r"(?:\+?\d[\d\s-]{7,15}\d)", text)
        for cand in candidates:
            compact = re.sub(r"[\s-]", "", cand)
            norm = normalize_phone_number(compact, default_region="ZM")
            if norm:
                return norm
        return None


def handle_interrupt(
    db: Session,
    conversation: Conversation,
    utterance_until_interrupt: str,
) -> None:
    """Synchronize conversation memory when caller barges in mid-utterance."""
    last_assistant = db.scalar(
        select(CallMessage)
        .where(
            CallMessage.conversation_id == conversation.id,
            CallMessage.role == "assistant",
        )
        .order_by(CallMessage.sequence_number.desc())
    )
    if last_assistant:
        last_assistant.was_interrupted = True
        last_assistant.spoken_content = utterance_until_interrupt
        if utterance_until_interrupt.strip():
            last_assistant.content = utterance_until_interrupt.strip()
        db.commit()


def finalize_conversation(db: Session, conversation: Conversation) -> CallSummary:
    """Create or update a CallSummary based on actual messages, tools, and journeys."""
    existing = db.scalar(
        select(CallSummary).where(CallSummary.conversation_id == conversation.id)
    )
    service_name = None
    if conversation.primary_service_id:
        svc = db.get(GovernmentService, conversation.primary_service_id)
        if svc:
            service_name = svc.name

    tools = db.scalars(
        select(AgentToolExecution).where(AgentToolExecution.conversation_id == conversation.id)
    ).all()
    tool_names = [t.tool_name for t in tools]

    journey = db.scalar(
        select(ServiceJourney).where(ServiceJourney.conversation_id == conversation.id)
    )
    next_steps = []
    if journey and journey.checklist_json:
        next_steps = journey.checklist_json.get("outstanding", [])[:5]

    resolution_status = "resolved"
    if "create_support_case" in tool_names:
        resolution_status = "escalated"
    elif not tools and conversation.turn_count <= 1:
        resolution_status = "partial"

    user_turns = [m.content for m in conversation.messages if m.role == "user"]
    summary_text = (
        f"Handled {len(user_turns)} caller turn(s) via {conversation.channel}. "
        + (f"Primary service: {service_name}. " if service_name else "No specific service matched. ")
        + (f"Tools invoked: {', '.join(sorted(set(tool_names)))}." if tool_names else "No backend tools invoked.")
    )

    if existing:
        existing.summary_text = summary_text
        existing.identified_service_name = service_name
        existing.resolution_status = resolution_status
        existing.next_steps_json = next_steps
        db.commit()
        return existing

    summary = CallSummary(
        conversation_id=conversation.id,
        summary_text=summary_text,
        identified_service_name=service_name,
        resolution_status=resolution_status,
        next_steps_json=next_steps,
        unresolved_questions_json=[],
    )
    db.add(summary)
    if conversation.status == "active":
        conversation.status = "completed"
    conversation.outcome_status = resolution_status
    db.commit()
    return summary
