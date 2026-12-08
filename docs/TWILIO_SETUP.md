# Twilio Voice (Conversation Relay) & SMS Setup Guide

This guide follows the official Twilio ConversationRelay documentation (`https://www.twilio.com/docs/voice/conversationrelay`).

## 1. Prerequisites

1. Create a Twilio account at `https://www.twilio.com/try-twilio`.
2. Purchase a Voice + SMS capable Twilio phone number.
3. Ensure your FastAPI backend is publicly reachable over HTTPS (`https://your-backend.onrender.com`) and WebSocket TLS (`wss://your-backend.onrender.com/api/v1/twilio/ws`).
   - For local testing against a real phone, run `ngrok http 8000` and set:
     - `TWILIO_WEBHOOK_BASE_URL=https://<ngrok-id>.ngrok-free.app`
     - `TWILIO_WEBSOCKET_URL=wss://<ngrok-id>.ngrok-free.app/api/v1/twilio/ws`

## 2. Configure Voice Number in Twilio Console

1. Open **Phone Numbers → Manage → Active numbers** and click your Twilio number.
2. Under **Voice Configuration**:
   - **Configure with**: Webhook, TwiML Bin, Function, Studio Flow, Proxy Service
   - **A call comes in**: Webhook
     - URL: `https://<your-backend>/api/v1/twilio/voice/incoming`
     - HTTP Method: `POST`
   - **Primary handler fails**:
     - Option A (Backend route): Webhook → `https://<your-backend>/api/v1/twilio/voice/fallback` (`POST`)
     - Option B (Independent redundancy if Render is offline): TwiML Bin hosted inside Twilio returning a graceful `<Say>` + `<Hangup/>`
   - **Call status changes**: Webhook
     - URL: `https://<your-backend>/api/v1/twilio/voice/status`
     - HTTP Method: `POST`
3. Save changes.

## 3. Configure SMS (Programmable Messaging)

1. Either use your Twilio Phone Number (`TWILIO_PHONE_NUMBER`) or create a **Messaging Service** (`TWILIO_MESSAGING_SERVICE_SID`).
2. Under **Messaging Service → Integration → Incoming Messages** (or Phone Number → Messaging → **A message comes in**):
   - Replace Twilio's default demo URL with `https://<your-backend>/api/v1/twilio/sms/incoming` (`HTTP POST`), or select **Drop the message**.
3. Ensure **Geo Permissions** in Twilio Messaging Settings enable **Zambia (+260)** and **US/Canada (+1)** (for international judges).
4. GovZa automatically passes `status_callback=https://<your-backend>/api/v1/twilio/sms/status` on outbound SMS messages so delivery receipts (`queued`, `sent`, `delivered`, `failed`, `undelivered`) update in real time.

## 4. Conversation Relay Protocol Summary

1. Caller dials Twilio number → Twilio `POST`s to `/api/v1/twilio/voice/incoming`.
2. Backend validates `X-Twilio-Signature` and responds with TwiML:
   ```xml
   <Response>
     <Connect action="https://<your-backend>/api/v1/twilio/voice/connect-action">
       <ConversationRelay
         url="wss://<your-backend>/api/v1/twilio/ws"
         welcomeGreeting="Hello, welcome to GovZa..."
         ttsProvider="ElevenLabs"
         voice="Jessica"
         transcriptionProvider="Deepgram"
         speechModel="nova-2-general"
         language="en-US"
         interruptible="true"
         interruptSensitivity="medium"
         dtmfDetection="true"
       />
     </Connect>
   </Response>
   ```
3. Twilio connects to `wss://<your-backend>/api/v1/twilio/ws` and sends `setup`, `prompt`, `interrupt`, `dtmf`, and `error` JSON events.
4. Backend streams `{"type": "text", "token": "...", "last": true/false}` and `{"type": "end", "handoffData": "..."}`.
5. When the caller interrupts mid-sentence, Twilio sends `{"type": "interrupt", "utteranceUntilInterrupt": "..."}` and GovZa truncates the assistant's last stored utterance so LLM memory matches what the caller actually heard.
