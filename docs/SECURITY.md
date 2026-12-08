# Security & Privacy Architecture

## Authentication & RBAC

- **Password Hashing**: `bcrypt` with per-password random salt.
- **JWT Sessions**: Short-lived access tokens (`HS256`) + refresh tokens.
- **Roles**:
  - `super_admin`: Full platform access, user creation, system settings, agent config, audit logs.
  - `admin`: Manage services, knowledge base, call history, SMS logs, support cases.
  - `support_agent`: View assigned/unassigned support cases, add notes, update case status, review call summaries.
- **Bootstrap**: Initial admin user is created exclusively via environment variables (`ADMIN_EMAIL` / `ADMIN_INITIAL_PASSWORD`) with no hardcoded production credentials.
- **Recovery**: Tokenized password reset flow or server-side CLI (`python manage.py reset-admin-password --email ... --password ...`).

## Caller Privacy & Data Minimization

- **No Sensitive Credential Collection**: System prompt and code guardrails explicitly prohibit asking callers for passwords, banking PINs, OTPs, card CVVs, or reading NRC/TPIN numbers aloud.
- **Phone Number Masking**: UI endpoints and tool execution logs mask caller phone numbers (`+260***1234`).
- **Explicit Consent**: `send_sms()` and `save_progress()` refuse execution unless `consent_granted=True`.
- **No Raw Audio Storage**: Call audio is never recorded or stored by default.
- **Retention**: Configurable `DATA_RETENTION_DAYS` (default 90 days).

## Infrastructure & Webhook Security

- **Twilio Signature Validation**: `X-Twilio-Signature` verified via `twilio.request_validator.RequestValidator` on voice incoming, voice status, connect action, and SMS status webhooks.
- **Rate Limiting**: `slowapi` default rate limiter (`60/minute` configurable).
- **Security Headers & CORS**: Strict `ALLOWED_ORIGINS`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`.
- **Log Redaction**: Structured JSON logs scrub OpenAI keys, Bearer tokens, and Twilio SIDs.
