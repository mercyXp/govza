"""Structured logging with request/conversation context and secret redaction."""

import contextvars
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

request_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
conversation_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("conversation_id", default="-")

_SENSITIVE_PATTERNS = [
    (re.compile(r"(sk-[A-Za-z0-9_-]{12,})"), "[REDACTED_API_KEY]"),
    (re.compile(r"(Bearer\s+[A-Za-z0-9._-]+)", re.IGNORECASE), "Bearer [REDACTED]"),
    (re.compile(r"(AC[0-9a-fA-F]{32})"), "AC[REDACTED_SID]"),
]


def redact_sensitive(text: str) -> str:
    """Scrub API keys, bearer tokens, and Twilio SIDs from log messages."""
    result = text
    for pattern, replacement in _SENSITIVE_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


class ContextJsonFormatter(logging.Formatter):
    """JSON log formatter with request/conversation correlation and redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_ctx.get("-"),
            "conversation_id": conversation_id_ctx.get("-"),
            "message": redact_sensitive(record.getMessage()),
        }
        if record.exc_info:
            payload["exception"] = redact_sensitive(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger for structured output."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler()
    handler.setFormatter(ContextJsonFormatter())
    root.handlers = [handler]
