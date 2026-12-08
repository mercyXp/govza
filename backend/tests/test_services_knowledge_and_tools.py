"""Tests for services CRUD, RAG knowledge retrieval, fee verification, SMS consent, and support cases."""

import pytest
from app.agent.tools.registry import (
    create_support_case,
    generate_checklist,
    get_official_fees,
    get_service_requirements,
    request_callback,
    save_progress,
)
from app.core.security import normalize_phone_number
from app.integrations.sms.twilio_sms import send_sms_via_twilio
from app.knowledge.retrieval import retrieve_knowledge
from tests.conftest import auth_headers


def test_public_services_and_health(client):
    assert client.get("/health").status_code == 200
    assert client.get("/health/ready").json()["database"]["connected"] is True

    svcs = client.get("/api/v1/public/services").json()
    slugs = {s["slug"] for s in svcs}
    assert {"company-incorporation", "business-name-registration", "tpin-registration"}.issubset(slugs)

    detail = client.get("/api/v1/public/services/company-incorporation")
    assert detail.status_code == 200
    assert detail.json()["institution"]["code"] == "PACRA"


def test_admin_service_and_knowledge_crud(client):
    hdrs = auth_headers(client, "admin@govza.example", "AdminPass!123")
    insts = client.get("/api/v1/admin/institutions", headers=hdrs).json()
    pacra_id = next(i["id"] for i in insts if i["code"] == "PACRA")

    created = client.post(
        "/api/v1/admin/services",
        headers=hdrs,
        json={
            "institution_id": pacra_id,
            "slug": "annual-returns-filing",
            "name": "Annual Returns Filing",
            "category": "Compliance",
            "description": "Annual statutory filing with PACRA.",
            "verification_status": "verified",
            "is_published": True,
        },
    )
    assert created.status_code == 201
    svc_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/admin/services/{svc_id}",
        headers=hdrs,
        json={"estimated_processing_time": "Same day online"},
    )
    assert updated.status_code == 200
    assert updated.json()["estimated_processing_time"] == "Same day online"

    kb_created = client.post(
        "/api/v1/admin/knowledge/documents",
        headers=hdrs,
        json={
            "title": "PACRA Annual Returns Guidance",
            "category": "Compliance",
            "raw_content": "Registered companies must file annual returns with PACRA within statutory timelines.",
            "source_url": "https://www.pacra.org.zm",
            "institution_id": pacra_id,
            "verification_status": "verified",
            "is_published": True,
        },
    )
    assert kb_created.status_code == 201
    assert kb_created.json()["chunk_count"] >= 1

    search = client.post(
        "/api/v1/admin/knowledge/search",
        headers=hdrs,
        json={"query": "annual returns PACRA", "verified_only": True},
    )
    assert search.status_code == 200
    assert len(search.json()["hits"]) >= 1


@pytest.mark.asyncio
async def test_tools_fees_checklist_sms_consent_and_cases(test_db):
    with test_db() as db:
        # Verified fees vs unverified fees
        inc_fees = get_official_fees(db, service_id="company-incorporation")
        assert inc_fees["found"] is True
        assert inc_fees["has_unverified_fees"] is False

        bn_fees = get_official_fees(db, service_id="business-name-registration")
        assert bn_fees["found"] is True
        assert bn_fees["has_unverified_fees"] is True
        assert "Fee not currently verified" in bn_fees["fees"][0]["display_text"]

        # Requirements & Checklist
        reqs = get_service_requirements(db, service_id="tpin-registration")
        assert reqs["institution"] == "ZRA"
        checklist = generate_checklist(db, service_id="company-incorporation", caller_answers={"has_proposed_name": True})
        assert checklist["found"] is True
        assert "Selected proposed business/company name" in checklist["completed_items"]

        # Phone normalization (+260 Zambia)
        assert normalize_phone_number("0977123456", "ZM") == "+260977123456"
        assert normalize_phone_number("not-a-phone", "ZM") is None

        # SMS refused without consent
        denied = send_sms_via_twilio(
            db, recipient_phone="+260977123456", body="Test", consent_granted=False
        )
        assert denied["sent"] is False
        assert denied["status"] == "consent_required"

        # SMS with consent but missing Twilio credentials returns unconfigured honestly
        unconf = send_sms_via_twilio(
            db, recipient_phone="0977123456", body="Checklist", consent_granted=True
        )
        assert unconf["sent"] is False
        assert unconf["status"] == "unconfigured"

        # Save progress consent enforcement
        assert save_progress(db, conversation_id=None, caller_id=None, service_id="tpin-registration", consent_granted=False)["saved"] is False
        saved = save_progress(db, conversation_id=None, caller_id=None, service_id="tpin-registration", consent_granted=True)
        assert saved["saved"] is True

        # Support case & callback
        sc = create_support_case(db, conversation_id=None, issue_category="general", summary="Needs assistance")
        assert sc["case_number"].startswith("GVZ-")
        cb = request_callback(
            db,
            conversation_id=None,
            phone_number="0977123456",
            preferred_window="Morning",
            reason="Follow-up",
            consent_granted=True,
        )
        assert cb["status"] == "pending_staff_review"

        # RAG unpublished doc is excluded
        hits = await retrieve_knowledge(db, "incorporate a limited company", verified_only=True)
        assert len(hits) >= 1
        assert all(h.verification_status == "verified" for h in hits)


def test_outbound_demo_call_trigger_and_multi_llm_providers(client, test_db):
    from datetime import datetime, timezone
    from app.core.rate_limit import limiter
    from app.integrations.llm.provider import LLMProvider
    from app.models import Call, Conversation

    limiter._storage.reset()

    # 1. Valid phone & consent when Twilio is unconfigured returns honest unconfigured + 300s cap
    unconf = client.post(
        "/api/v1/public/call-me",
        json={"phone_number": "0977123456", "consent_granted": True},
    )
    assert unconf.status_code == 200
    assert unconf.json()["initiated"] is False
    assert unconf.json()["status"] == "unconfigured"
    assert unconf.json()["max_duration_seconds"] == 300

    # 2. Consent enforcement
    no_consent = client.post(
        "/api/v1/public/call-me",
        json={"phone_number": "0977123456", "consent_granted": False},
    )
    assert no_consent.status_code == 400

    # 3. Per-IP anti-fraud rate limit (2/minute) blocks 3rd call immediately
    rate_limited = client.post(
        "/api/v1/public/call-me",
        json={"phone_number": "0977123456", "consent_granted": True},
    )
    assert rate_limited.status_code == 429

    # Reset IP limiter and verify invalid phone + per-destination hourly cap
    limiter._storage.reset()
    bad_phone = client.post(
        "/api/v1/public/call-me",
        json={"phone_number": "invalid-number", "consent_granted": True},
    )
    assert bad_phone.status_code == 400

    with test_db() as db:
        conv = Conversation(channel="twilio_voice", status="active")
        db.add(conv)
        db.flush()
        for idx in range(2):
            db.add(
                Call(
                    conversation_id=conv.id,
                    twilio_call_sid=f"CAcap{idx}",
                    from_number_masked="+260***3456",
                    direction="outbound",
                    status="completed",
                    started_at=datetime.now(timezone.utc),
                )
            )
        db.commit()

    phone_capped = client.post(
        "/api/v1/public/call-me",
        json={"phone_number": "+260977123456", "consent_granted": True},
    )
    assert phone_capped.status_code == 429

    # Multi-provider configuration check (OpenAI, Gemini, Anthropic)
    for prov in ("openai", "gemini", "anthropic"):
        llm = LLMProvider(provider=prov)
        assert llm.is_configured is False

