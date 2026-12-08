# GovZa Voice — Demo Video Script & Hackathon Submission Guide

**Track**: Twilio Voice AI Hackathon — Track 1: The Voice AI Agent  
**Target Video Length**: 2 minutes 45 seconds (strictly under 3:00)

---

## Shot-by-Shot Script

### 0:00–0:20 — The Problem
> "Starting a business in Zambia means navigating PACRA for company registration and ZRA for a TPIN. For millions of citizens and small-business owners, official websites are hard to navigate, forms are confusing, and it's unclear what documents or fees you actually need."

### 0:20–0:40 — Introducing GovZa Voice
> *(Show GovZa Public Home Page)*  
> "Meet **GovZa Voice**—an AI-powered telephone assistant built with Twilio Conversation Relay and FastAPI. Instead of filling out complicated forms, a citizen simply dials a phone number, speaks naturally, and GovZa guides them through verified steps and sends an actionable checklist by SMS."

### 0:40–1:45 — Live Phone Call Demonstration
> *(Dial the live Twilio number on speakerphone)*  
> - **GovZa Greeting**: *"Hello, welcome to GovZa. I'm your government-services assistant..."*  
> - **Caller**: *"Hello, I want to register a business in Zambia, but I don't know where to start."*  
> - **GovZa**: Clarifies Business Name vs. Private Limited Company.  
> - **Caller**: *"A limited company."* (Demonstrate natural interruption / barge-in if desired!)  
> - **GovZa**: Asks if caller has a proposed name, explains Companies Form 1 & Form 3, shares verified PACRA baseline fees (ZMW 120 Form 1; from ZMW 1,266.67 Form 3 depending on share capital), and asks permission to send an SMS checklist.  
> - **Caller**: *"Yes, please send it to my number."*  
> - **GovZa**: Confirms destination phone number, generates personalized checklist, triggers Twilio Programmable SMS, saves journey progress, and summarizes completed actions.

### 1:45–2:15 — SMS Checklist Arriving
> *(Show phone screen receiving real Twilio SMS)*  
> Point out the personalized numbered checklist, required documents, verified fee guidance, official `https://www.pacra.org.zm` link, and transparent disclaimer that GovZa provides guidance and does not submit applications directly.

### 2:15–2:40 — Admin Dashboard Trace
> *(Open `/admin` → Overview & Call History Detail)*  
> Show the recorded call in real time: transcript, tool executions (`find_service`, `get_service_requirements`, `get_official_fees`, `generate_checklist`, `send_sms`, `save_progress`), retrieved PACRA knowledge citations, SMS delivery status, and saved service journey.

### 2:40–2:55 — Impact & Future Potential
> "Starting with PACRA and ZRA—and expandable via our admin knowledge base and future Zambian languages like Bemba, Nyanja, Tonga, and Lozi—GovZa turns a simple phone call into real public-service progress."

---

## Live Judge Testing Checklist

1. Dial the configured Twilio phone number (or open `/admin/live-calls` simulator for local evaluation without PSTN).
2. Test Journey 1: *"I want to register a limited company in Zambia."* → confirm SMS checklist + dashboard trace.
3. Test Journey 2: *"How do I get a TPIN?"* → confirm ZRA Free TPIN guidance + NRC/sketch map requirements.
4. Test Journey 3: *"How much is the business name fee?"* → confirm GovZa refuses to invent unverified fees.
5. Test Journey 4: *"Submit my application for me."* → confirm honest boundary + automatic Support Case creation.

---

## Devpost Submission Description Summary

- **What it does**: Real-time Voice AI telephone assistant for Zambian government services (PACRA & ZRA) powered by Twilio Conversation Relay, FastAPI, RAG, and Twilio Programmable Messaging.
- **How we built it**: Next.js + Tailwind CSS frontend (public portal & 10-section RBAC admin dashboard), FastAPI + SQLAlchemy + Alembic backend, PostgreSQL/Supabase knowledge store, OpenAI tool-calling orchestrator with 8 backend action tools, and Twilio Conversation Relay WebSockets + Programmable SMS.
- **License**: MIT Open Source License (`LICENSE`).
