"""Tests for Twilio TwiML webhook, Conversation Relay WebSocket protocol, and status callbacks."""

import json
import xml.etree.ElementTree as ET
from sqlalchemy import select
from app.models import Call, CallMessage, SmsMessage


def test_twilio_incoming_webhook_returns_valid_conversation_relay_twiml(client):
    resp = client.post(
        "/api/v1/twilio/voice/incoming",
        data={
            "CallSid": "CA1234567890abcdef1234567890abcdef",
            "From": "+260977112233",
            "To": "+15005550006",
            "CallStatus": "ringing",
        },
    )
    assert resp.status_code == 200
    assert "application/xml" in resp.headers["content-type"]

    root = ET.fromstring(resp.text)
    assert root.tag == "Response"
    connect = root.find("Connect")
    assert connect is not None
    relay = connect.find("ConversationRelay")
    assert relay is not None
    assert "wss://" in relay.attrib["url"] or "ws://" in relay.attrib["url"]
    assert relay.attrib["interruptible"] == "true"


def test_twilio_websocket_conversation_relay_lifecycle_and_interrupt(client, test_db):
    # Initialize call via incoming webhook first
    call_sid = "CAabcdef1234567890abcdef1234567890"
    client.post(
        "/api/v1/twilio/voice/incoming",
        data={"CallSid": call_sid, "From": "+260977112233", "To": "+15005550006"},
    )

    with client.websocket_connect("/api/v1/twilio/ws") as ws:
        ws.send_text(
            json.dumps(
                {
                    "type": "setup",
                    "sessionId": "VX0001",
                    "callSid": call_sid,
                    "from": "+260977112233",
                    "to": "+15005550006",
                }
            )
        )
        ws.send_text(
            json.dumps(
                {
                    "type": "prompt",
                    "voicePrompt": "I want to incorporate a limited company in Zambia.",
                }
            )
        )

        tokens = []
        while True:
            frame = ws.receive_json()
            assert frame["type"] == "text"
            tokens.append(frame["token"])
            if frame.get("last") is True:
                break
        full_reply = "".join(tokens)
        assert "PACRA" in full_reply or "proposed" in full_reply.lower()

        # Simulate barge-in interrupt
        ws.send_text(
            json.dumps(
                {
                    "type": "interrupt",
                    "utteranceUntilInterrupt": "Great, I can guide you",
                }
            )
        )

        # Follow-up prompt after interrupt
        ws.send_text(json.dumps({"type": "prompt", "voicePrompt": "Goodbye"}))
        end_seen = False
        while True:
            frame = ws.receive_json()
            if frame["type"] == "end":
                end_seen = True
                break
            if frame["type"] == "text" and frame.get("last"):
                # Receive final end frame next
                nxt = ws.receive_json()
                assert nxt["type"] == "end"
                end_seen = True
                break
        assert end_seen

    with test_db() as db:
        call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
        assert call is not None
        assert call.status == "completed"
        msgs = db.scalars(
            select(CallMessage).where(CallMessage.conversation_id == call.conversation_id)
        ).all()
        assert any(m.was_interrupted and m.spoken_content == "Great, I can guide you" for m in msgs)


def test_twilio_status_and_sms_callbacks(client, test_db):
    call_sid = "CA99999999999999999999999999999999"
    client.post(
        "/api/v1/twilio/voice/incoming",
        data={"CallSid": call_sid, "From": "+260977998877", "To": "+15005550006"},
    )
    status_resp = client.post(
        "/api/v1/twilio/voice/status",
        data={"CallSid": call_sid, "CallStatus": "completed", "CallDuration": "42"},
    )
    assert status_resp.status_code == 200

    with test_db() as db:
        call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
        assert call.status == "completed"
        assert call.duration_seconds == 42

        sms = SmsMessage(
            recipient_e164="+260977998877",
            recipient_masked="+260***8877",
            body="Test",
            consent_granted=True,
            twilio_message_sid="SM123456",
            status="queued",
        )
        db.add(sms)
        db.commit()

    sms_cb = client.post(
        "/api/v1/twilio/sms/status",
        data={"MessageSid": "SM123456", "MessageStatus": "delivered"},
    )
    assert sms_cb.status_code == 200
    with test_db() as db:
        sms = db.scalar(select(SmsMessage).where(SmsMessage.twilio_message_sid == "SM123456"))
        assert sms.status == "delivered"


def test_twilio_voice_fallback_and_incoming_sms(client, test_db):
    call_sid = "CAfallback1234567890abcdef123456"
    client.post(
        "/api/v1/twilio/voice/incoming",
        data={"CallSid": call_sid, "From": "+260977998877", "To": "+12722133898"},
    )

    fb = client.post(
        "/api/v1/twilio/voice/fallback",
        data={"CallSid": call_sid, "ErrorCode": "11200", "ErrorUrl": "https://govza.onrender.com/api/v1/twilio/voice/incoming"},
    )
    assert fb.status_code == 200
    assert "application/xml" in fb.headers["content-type"]
    root = ET.fromstring(fb.text)
    assert root.tag == "Response"
    assert root.find("Say") is not None
    assert "temporarily unable" in root.find("Say").text.lower()
    assert root.find("Hangup") is not None

    with test_db() as db:
        call = db.scalar(select(Call).where(Call.twilio_call_sid == call_sid))
        assert call.status == "failed"
        assert call.disconnect_reason == "fallback_triggered:11200"

    sms_in = client.post(
        "/api/v1/twilio/sms/incoming",
        data={"From": "+260977998877", "Body": "Hello"},
    )
    assert sms_in.status_code == 200
    assert "application/xml" in sms_in.headers["content-type"]
    sms_root = ET.fromstring(sms_in.text)
    assert sms_root.tag == "Response"
    assert "GovZa Voice" in sms_root.find("Message").text

