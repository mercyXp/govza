# Production Deployment Guide (Supabase + Render + Vercel)

## 1. Database — Supabase PostgreSQL

1. Create a Supabase project.
2. In **SQL Editor**, optionally enable `pgvector`:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Copy the Supabase Transaction/Session Pooler connection string and format it for SQLAlchemy + `psycopg` v3:
   ```text
   postgresql+psycopg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require
   ```
4. Run migrations and initial seed from a machine with access to `DATABASE_URL`:
   ```bash
   cd backend
   alembic upgrade head
   python manage.py seed
   ```

## 2. Backend — Render Web Service

Create a **Web Service** in Render pointing to the `backend` root directory:

- **Runtime**: Python 3.12
- **Build Command**: `pip install -r requirements.txt && alembic upgrade head`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health/ready`

Required Render Environment Variables:
- `APP_ENV=production`
- `DATABASE_URL=<supabase connection string>`
- `SECRET_KEY=<48-byte random URL-safe secret>`
- `FRONTEND_URL=https://<your-vercel-domain>`
- `ALLOWED_ORIGINS=https://<your-vercel-domain>`
- `BACKEND_URL=https://<your-render-service>.onrender.com`
- `ADMIN_EMAIL=<your-admin-email>`
- `ADMIN_INITIAL_PASSWORD=<strong-12+-char-password>`
- `AI_PROVIDER=openai`
- `OPENAI_API_KEY=<your-openai-key>`
- `AI_MODEL=gpt-4o-mini`
- `TWILIO_ACCOUNT_SID=<AC...>`
- `TWILIO_AUTH_TOKEN=<token>`
- `TWILIO_PHONE_NUMBER=<+1... or +260...>`
- `TWILIO_MESSAGING_SERVICE_SID=<MG... optional>`
- `TWILIO_WEBHOOK_BASE_URL=https://<your-render-service>.onrender.com`
- `TWILIO_WEBSOCKET_URL=wss://<your-render-service>.onrender.com/api/v1/twilio/ws`
- `TWILIO_VALIDATE_SIGNATURE=true`

> **Note**: Render Web Services support WebSockets (`wss://`) natively on HTTPS URLs. Ensure you use `wss://` (not `ws://`) in `TWILIO_WEBSOCKET_URL`.

## 3. Frontend — Vercel

Import the repository in Vercel with **Root Directory** set to `frontend`:

- **Framework Preset**: Next.js
- **Build Command**: `npm run build`
- **Environment Variables**:
  - `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com`

## 4. Post-Deployment Verification

1. Visit `https://<your-render-service>.onrender.com/health/ready` and verify `database.connected = true` and Twilio/AI flags are `true`.
2. Sign in at `https://<your-vercel-domain>/admin/login`.
3. Configure Twilio webhooks (see [TWILIO_SETUP.md](./TWILIO_SETUP.md)).
4. Place a live test call and verify the call trace and SMS record appear in the Admin Dashboard.
