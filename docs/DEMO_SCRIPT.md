# GovZa Voice — Demo Video Script & Devpost Submission Package

**Track**: Twilio Voice AI Hackathon — Track 1: The Voice AI Agent  
**Target Video Length**: 2 minutes 35 seconds (strictly under 3:00; live call starts in the first 10 seconds!)

---

## Shot-by-Shot Video Script (No setup, loading screens, or dead air)

### 0:00–0:15 — Live Call Hook (First 15 Seconds!)
> *(Start directly with phone ringing/answering on speakerphone)*  
> - **GovZa Voice (Live Twilio Audio)**: *"Hello, welcome to GovZa. I'm your government-services assistant. I can help you understand services such as business registration and tax registration. What would you like help with today?"*  
> - **Caller**: *"Hello, I want to start a business in Zambia, but I don't know where to start."*  
> - **Text overlay**: `GovZa Voice — Real-time Twilio Conversation Relay hotline for Zambia`

### 0:15–1:15 — Real-Time Multi-Turn Voice Guidance + Interruption + Action
> - **GovZa**: Clarifies **Business Name** vs **Private Limited Company** with PACRA.  
> - **Caller** *(demonstrating barge-in interruption)*: *"A limited company—and yes, I already have a proposed name."*  
> - **GovZa**: Smoothly acknowledges the interruption, retrieves verified PACRA requirements (`Companies Form 1` & `Form 3`) and baseline fees (`ZMW 120.00` Form 1; from `ZMW 1,266.67` Form 3 depending on share capital), and asks permission to send a personalized SMS checklist.  
> - **Caller**: *"Yes, send it to my number."*  
> - **GovZa**: Confirms the phone number, invokes `generate_checklist()`, `send_sms()`, and `save_progress()`, and confirms the checklist is on its way.

### 1:15–1:45 — SMS Checklist Arriving on Phone
> *(Show real Twilio Programmable Messaging SMS arriving on screen)*  
> Highlight the numbered checklist, required documents, verified baseline fees, official `https://www.pacra.org.zm` link, and transparent disclaimer.

### 1:45–2:15 — Admin Dashboard & Traceability
> *(Cut directly to `/admin` & `/admin/calls/[id]`)*  
> Show the recorded call in real time: transcript (including the barge-in interrupt marker), executed backend tools with latencies, retrieved PACRA knowledge citations, SMS delivery status, and saved `ServiceJourney`.

### 2:15–2:35 — Why It Matters & Architecture Recap
> *(Show architecture diagram & public services portal)*  
> "GovZa turns confusing government portals into a calm, verified phone call—starting with PACRA and ZRA in Zambia, built on Twilio Conversation Relay, Twilio Programmable SMS, FastAPI, RAG, and Next.js."

---

## Ready-to-Paste Devpost Written Description

### What GovZa Voice Does
GovZa Voice is a real-time Voice AI telephone assistant that helps Zambian citizens, entrepreneurs, and small-business owners navigate government procedures through a simple phone call—starting with **PACRA** (business name registration & company incorporation) and **ZRA** (TPIN & tax registration). Instead of forcing callers through complex websites or robotic IVR menus, GovZa asks clear clarifying questions, retrieves verified requirements and fees, generates a personalized checklist, sends follow-up instructions and official links via **SMS** (with explicit consent), saves journey progress, and creates support cases or callback requests when human review is needed.

### Who It Is For
First-time founders, informal traders formalizing their businesses, and everyday citizens across Zambia who have reliable phone access and want plain-English, trustworthy guidance without administrative jargon or hallucinated fees.

### How It Uses Twilio
- **Twilio Voice + Conversation Relay (`<Connect><ConversationRelay>`)**: Handles low-latency speech-to-text, natural text-to-speech, DTMF detection, and live barge-in interruptions (`utteranceUntilInterrupt` history synchronization) over a bidirectional FastAPI WebSocket (`/api/v1/twilio/ws`).
- **Twilio Programmable Messaging**: Sends consent-verified, personalized checklists with official PACRA/ZRA links and tracks delivery receipts via `/api/v1/twilio/sms/status`.
- **Hosted Outbound Demo Trigger**: Includes both an inbound Twilio phone number and an outbound `/how-it-works` call trigger (`POST /api/v1/public/call-me`) for judge testing.

---

## Live Judge Testing Checklist

1. **Phone / Outbound Trigger**: Dial the submitted Twilio number, or visit `/how-it-works` → **Have GovZa Call Your Phone** to trigger a live outbound Conversation Relay call.
2. **Primary Journey**: *"I want to register a business in Zambia"* → *"A limited company"* → confirm proposed name → consent to SMS checklist.
3. **Second Journey**: *"How do I get a TPIN?"* → verify ZRA free TPIN steps & NRC/sketch map requirements.
4. **Guardrail Check**: *"How much is the business name fee?"* → verify GovZa honestly reports unverified tariffs instead of guessing; *"Submit my application for me"* → verify honest refusal + Support Case creation.
5. **Admin Console**: Sign in at `/admin/login` (credentials provided in Devpost testing notes) to inspect the live call trace, tool executions, citations, SMS delivery status, and service/knowledge management.
