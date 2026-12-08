# Local Development Setup Guide

## Prerequisites

- **Python 3.12+**
- **Node.js 20+** and `npm`
- **PostgreSQL** (optional for quick local dev—SQLite fallback works out of the box; Supabase PostgreSQL recommended for staging/production)

## 1. Configure Environment Variables

Copy `.env.example` to `.env` in the repository root:

```bash
cp .env.example .env
```

Minimum required variables for local development:

```env
SECRET_KEY=replace-with-random-string-at-least-32-chars
DATABASE_URL=sqlite:///./govza_local.db
ADMIN_EMAIL=admin@govza.example
ADMIN_INITIAL_PASSWORD=YourStrongAdminPassword123!
```

Optional credentials for live AI and Twilio phone/SMS:
- `OPENAI_API_KEY`: enables LLM-powered conversational orchestration and OpenAI embeddings. Without it, GovZa uses its grounded deterministic tool-calling engine so local testing still works.
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`: enables live PSTN calls and Programmable SMS.

## 2. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
python manage.py seed
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify health:
- `http://localhost:8000/health`
- `http://localhost:8000/health/ready`

## 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` for the public website, or `http://localhost:3000/admin/login` to sign into the Admin Console.

## 4. Run Automated Tests

Backend & AI journey tests:
```bash
cd backend
.venv\Scripts\python -m pytest -v
```

Frontend tests:
```bash
cd frontend
npm test
```
