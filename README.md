# GovZa Voice

> **Government services, made easier through conversation.**

**GovZa Voice** is a real-time Voice AI telephone assistant built for the **Twilio Voice AI Hackathon — Track 1: The Voice AI Agent**. It helps Zambian citizens, entrepreneurs, and small-business owners navigate essential government services—starting with **PACRA** (business name registration & company incorporation) and **ZRA** (TPIN & tax registration)—through natural phone calls that end with real, consent-verified actions: personalized checklists, Twilio SMS follow-ups, saved service journeys, and staff-tracked support cases.

---

## Key Features

- **Real-Time Telephone AI (Twilio Conversation Relay)**:
  - TwiML `<Connect><ConversationRelay>` incoming voice webhook (`/api/v1/twilio/voice/incoming`).
  - Bidirectional WebSocket protocol (`setup`, `prompt`, streaming `text`, `interrupt` barge-in history truncation, `dtmf`, `end`).
  - Call lifecycle & SMS delivery status webhooks.
- **Grounded RAG Knowledge Base (PACRA & ZRA)**:
  - Official source tracking (`pacra.org.zm`, `zra.org.zm`), verification statuses (`verified`, `unverified`, `pending_review`, `outdated`), and PDF/text ingestion.
  - Strict anti-hallucination guardrails: unverified fees explicitly report *"Fee not currently verified. Please confirm with the relevant institution."*
- **8 Real Backend Agent Action Tools**:
  - `find_service()`, `get_service_requirements()`, `get_official_fees()`, `generate_checklist()`, `send_sms()`, `save_progress()`, `create_support_case()`, `request_callback()`.
- **Consent & Privacy First**:
  - Explicit caller consent required before sending SMS or saving journey progress.
  - Supports Zambian `+260` phone normalization and masks phone numbers across UI and tool logs.
  - Never requests passwords, PINs, OTPs, or NRC/TPIN numbers aloud; no default call audio storage.
- **Public Website & 10-Section RBAC Admin Dashboard (Next.js App Router)**:
  - Public directory of verified services, requirements, documents, and official links.
  - Admin Console with JWT auth, 3 RBAC roles (`super_admin`, `admin`, `support_agent`), live call monitor, local conversation simulator, full call/tool/citation traces, service & knowledge CRUD, SMS history, support cases, Recharts analytics, and audit logs.

---

## Repository Structure

```text
govza/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── agent/               # System prompts, 8 action tools, multi-turn orchestrator
│   │   ├── api/                 # FastAPI routes (auth, public, admin, twilio, health)
│   │   ├── core/                # Config, structured logging, security, RBAC, +260 validation
│   │   ├── db/                  # SQLAlchemy engine, session, idempotent seeders
│   │   ├── integrations/        # Twilio ConversationRelay, Twilio SMS, LLM provider
│   │   ├── knowledge/           # Chunking, PDF extraction, embeddings, hybrid RAG retrieval
│   │   ├── models/              # 25 normalized SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   └── main.py              # FastAPI entrypoint
│   ├── tests/                   # Pytest backend, Twilio WebSocket, & 10 AI scenario tests
│   ├── manage.py                # CLI seed & admin password recovery
│   └── requirements.txt
├── frontend/
│   ├── app/                     # Next.js App Router (public pages + 10 admin pages)
│   ├── components/              # Navbar, Footer, AdminShell, StatusBadge
│   ├── lib/                     # API client & AuthProvider
│   ├── tests/                   # Vitest + React Testing Library tests
│   └── types/                   # TypeScript interfaces
├── docs/                        # Architecture, Setup, Deployment, Twilio, KB, Security, Demo
├── .env.example                 # Environment template
├── LICENSE                      # MIT Open Source License
└── README.md
```

---

## Quick Start (Local Development)

See [docs/SETUP.md](docs/SETUP.md) for full details.

```bash
# 1. Backend
cd backend
python -m venv .venv
.venv\Scripts\activate          # or: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
set ADMIN_EMAIL=admin@govza.example
set ADMIN_INITIAL_PASSWORD=ChangeMeNow!12345
python manage.py seed
uvicorn app.main:app --reload --port 8000

# 2. Frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

Visit:
- Public Website: `http://localhost:3000`
- Admin Dashboard: `http://localhost:3000/admin/login`
- Backend API Docs: `http://localhost:8000/docs`

---

## Running Tests

```bash
# Backend + Twilio WebSocket + 10 AI Scenarios
cd backend
.venv\Scripts\python -m pytest -v

# Frontend Unit & Component Tests
cd frontend
npm test
```

---

## Documentation

- [Architecture & Entity Relationships](docs/ARCHITECTURE.md)
- [Local Setup Guide](docs/SETUP.md)
- [Production Deployment (Supabase + Render + Vercel)](docs/DEPLOYMENT.md)
- [Twilio Conversation Relay & SMS Configuration](docs/TWILIO_SETUP.md)
- [Knowledge Base & Verification Policy](docs/KNOWLEDGE_BASE.md)
- [Security & Privacy Architecture](docs/SECURITY.md)
- [Demo Video Script & Submission Checklist](docs/DEMO_SCRIPT.md)

## License

MIT License — see [LICENSE](LICENSE).
