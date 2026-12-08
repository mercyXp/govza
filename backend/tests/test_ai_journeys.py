"""Automated AI behavior tests covering all 10 required conversational scenarios."""

from sqlalchemy import select
from app.models import SmsMessage, SupportCase
from tests.conftest import auth_headers


def _start_sim(client, headers, phone=None):
    resp = client.post(
        "/api/v1/agent/simulate/start",
        headers=headers,
        json={"caller_phone": phone},
    )
    assert resp.status_code == 200
    return resp.json()["conversation_id"]


def _turn(client, headers, conv_id, text):
    resp = client.post(
        "/api/v1/agent/simulate/turn",
        headers=headers,
        json={"conversation_id": conv_id, "utterance": text},
    )
    assert resp.status_code == 200
    return resp.json()


def test_ai_scenarios_1_to_10(client, test_db):
    hdrs = auth_headers(client, "admin@govza.example", "AdminPass!123")

    # Scenario 1 & 4: Incomplete request -> clarify business name vs limited company -> register limited company
    c1 = _start_sim(client, hdrs, "+260977100200")
    r1 = _turn(client, hdrs, c1, "I want to start a business in Zambia.")
    assert "business name" in r1["reply"].lower() and "limited company" in r1["reply"].lower()

    r2 = _turn(client, hdrs, c1, "A limited company.")
    assert "proposed" in r2["reply"].lower() and "name" in r2["reply"].lower()

    r3 = _turn(client, hdrs, c1, "Yes, I have a proposed name.")
    assert "form 1" in r3["reply"].lower() and "form 3" in r3["reply"].lower()

    # Scenario 6: Caller asks to repeat / simplify
    r_simple = _turn(client, hdrs, c1, "Can you explain that in simpler English?")
    assert "separate legal" in r_simple["reply"].lower() or "simple" in r_simple["reply"].lower()

    # Scenario 8: Caller requests SMS and confirms number
    r_sms_req = _turn(client, hdrs, c1, "Yes, send it to 0977100200")
    tool_names = [t["tool"] for t in r_sms_req["tool_calls"]]
    assert "generate_checklist" in tool_names
    assert "send_sms" in tool_names
    assert "save_progress" in tool_names

    # Scenario 2: Caller asks how to obtain a TPIN
    c2 = _start_sim(client, hdrs)
    r_tpin = _turn(client, hdrs, c2, "How do I get a TPIN?")
    assert "tpin" in r_tpin["reply"].lower() and "zra" in r_tpin["reply"].lower()

    # Scenario 3: Caller asks for fees that are NOT verified (Business Name tariff)
    c3 = _start_sim(client, hdrs)
    _turn(client, hdrs, c3, "I want to register a business name.")
    r_unverified = _turn(client, hdrs, c3, "How much is the business name fee?")
    assert "not currently verified" in r_unverified["reply"].lower()

    # Scenario 5: Caller changes mind mid-conversation
    c5 = _start_sim(client, hdrs)
    _turn(client, hdrs, c5, "I want to register a business name.")
    r_switch = _turn(client, hdrs, c5, "Actually I changed my mind, I want a limited company.")
    assert "limited company" in r_switch["reply"].lower()

    # Scenario 7: Question outside knowledge base -> transparent fallback + support case
    c7 = _start_sim(client, hdrs)
    r_oos = _turn(client, hdrs, c7, "How do I renew my passport at Immigration?")
    assert "don't have verified details" in r_oos["reply"].lower()
    assert any(t["tool"] == "create_support_case" for t in r_oos["tool_calls"])

    # Scenario 9: Caller refuses SMS consent -> NO SMS sent
    c9 = _start_sim(client, hdrs, "+260977555666")
    _turn(client, hdrs, c9, "How do I get a TPIN?")
    r_refuse = _turn(client, hdrs, c9, "No, do not send me an SMS.")
    assert "will not send" in r_refuse["reply"].lower()
    with test_db() as db:
        sms_for_refused = db.scalars(
            select(SmsMessage).where(SmsMessage.recipient_e164 == "+260977555666")
        ).all()
        assert len(sms_for_refused) == 0

    # Scenario 10: Caller asks GovZa to submit an application -> honest refusal + support case
    c10 = _start_sim(client, hdrs)
    r_submit = _turn(client, hdrs, c10, "Please submit my application for me right now.")
    assert "cannot submit" in r_submit["reply"].lower()
    assert any(t["tool"] == "create_support_case" for t in r_submit["tool_calls"])

    with test_db() as db:
        cases = db.scalars(select(SupportCase)).all()
        assert len(cases) >= 2
