# GovZa Voice — System Architecture

GovZa Voice is a real-time Voice AI government-services navigation and action agent built for Zambia (starting with **PACRA** and **ZRA**).

## High-Level Data Flow

```mermaid
flowchart LR
    Caller["Caller (PSTN Mobile / Landline)"] -->|"Dials Twilio Number"| TwilioVoice["Twilio Voice & ConversationRelay"]
    TwilioVoice -->|"POST /api/v1/twilio/voice/incoming"| TwiML["FastAPI TwiML Webhook"]
    TwiML -->|"<Connect><ConversationRelay wss://.../>"| TwilioVoice
    TwilioVoice <-->|"WSS JSON: setup, prompt, text, interrupt, dtmf, end"| Orchestrator["GovZa AI Orchestrator"]
    Orchestrator -->|"RAG Search"| KB["Knowledge Base (Chunks & Sources)"]
    Orchestrator -->|"Tool Calling"| Tools["8 Action Tools"]
    Tools -->|"Consent + Validated +260"| SMS["Twilio Programmable Messaging"]
    Tools --> DB["PostgreSQL / Supabase"]
    Admin["Admin Dashboard (Next.js)"] <-->|"JWT + RBAC REST API"| FastAPI["FastAPI Backend"]
    Public["Public Website (Next.js)"] -->|"Read-only Public API"| FastAPI
```

## Components

1. **Public Website (`frontend/app/`)**: Home, Services Directory, Service Detail, How It Works, About, Privacy, Contact.
2. **Authenticated Admin Dashboard (`frontend/app/admin/`)**: Overview, Live Calls + Simulator, Call History + Trace, AI Agent Settings, Government Services CRUD, Knowledge Base + RAG Search, SMS History, Support Cases + Callbacks, Analytics, System Settings + Audit Logs.
3. **FastAPI Backend (`backend/app/`)**: Async REST + WebSocket APIs, SlowAPI rate limiting, structured JSON logging with request/conversation IDs and secret redaction.
4. **AI Agent (`backend/app/agent/`)**: System prompt with strict anti-hallucination and privacy guardrails, provider-independent LLM client (`OpenAI` / `OpenAI-compatible`) with grounded tool-driven fallback, and barge-in truncation (`utteranceUntilInterrupt`).
5. **RAG Engine (`backend/app/knowledge/`)**: PDF/text extraction, sentence-aware chunking, embedding generation (OpenAI embeddings + lexical/synonym hybrid scoring), and metadata filtering (`is_published`, `verification_status`).
6. **Twilio Layer (`backend/app/integrations/twilio/`, `backend/app/integrations/sms/`)**: TwiML `<ConversationRelay>` generator, `X-Twilio-Signature` validation, WebSocket frame handler, call status & SMS delivery webhooks.

## Database Entity Relationships

- **RBAC**: `roles` 1—N `role_permissions` N—1 `permissions`; `roles` 1—N `users`.
- **Services**: `institutions` 1—N `services`; `services` 1—N `service_requirements`, `service_documents`, `service_fees`.
- **Knowledge**: `knowledge_sources` 1—N `knowledge_documents` 1—N `knowledge_chunks` (linked optionally to `institutions` and `services`).
- **Voice & Conversations**: `caller_profiles` 1—N `conversations`; `conversations` 1—N `calls`, `call_messages`, `agent_tool_executions`; `conversations` 1—1 `call_summaries`.
- **Actions**: `conversations` 1—N `service_journeys` (1—N `journey_steps`), `sms_messages`, `support_cases` (1—N `support_case_notes`), `callback_requests`.
- **Governance**: `audit_logs` (actor `users`), `system_settings`.
