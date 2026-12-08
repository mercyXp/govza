"""Security utilities: password hashing, JWT tokens, RBAC, phone validation, and PII masking."""

from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
import jwt
import phonenumbers
from phonenumbers import NumberParseException

from app.core.config import get_settings

ALGORITHM = "HS256"

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "super_admin": {
        "users:read",
        "users:write",
        "settings:read",
        "settings:write",
        "services:read",
        "services:write",
        "knowledge:read",
        "knowledge:write",
        "knowledge:verify",
        "calls:read",
        "sms:read",
        "cases:read",
        "cases:write",
        "cases:assign",
        "analytics:read",
        "audit:read",
        "agent:test",
    },
    "admin": {
        "services:read",
        "services:write",
        "knowledge:read",
        "knowledge:write",
        "knowledge:verify",
        "calls:read",
        "sms:read",
        "cases:read",
        "cases:write",
        "cases:assign",
        "analytics:read",
        "agent:test",
        "settings:read",
    },
    "support_agent": {
        "services:read",
        "knowledge:read",
        "calls:read",
        "cases:read",
        "cases:write",
        "sms:read",
        "analytics:read",
    },
}


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_token(
    subject: str,
    role: str,
    token_type: str = "access",
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if expires_delta is None:
        if token_type == "refresh":
            expires_delta = timedelta(days=settings.refresh_token_expire_days)
        else:
            expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": subject,
        "role": role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    settings = get_settings()
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])


def has_permission(role_name: str, permission: str) -> bool:
    """Return whether a role grants the specified permission."""
    perms = ROLE_PERMISSIONS.get(role_name, set())
    return permission in perms


def normalize_phone_number(phone: str, default_region: str = "ZM") -> Optional[str]:
    """
    Validate and format a phone number to E.164 (defaults to Zambia +260).
    Returns None if invalid.
    """
    if not phone or not isinstance(phone, str):
        return None
    cleaned = phone.strip()
    try:
        parsed = phonenumbers.parse(cleaned, default_region)
        if not phonenumbers.is_valid_number(parsed):
            return None
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except NumberParseException:
        return None


def mask_phone_number(phone: Optional[str]) -> str:
    """Mask middle digits of a phone number for privacy-safe dashboard display."""
    if not phone:
        return "Unknown"
    if len(phone) <= 6:
        return "***" + phone[-2:]
    return f"{phone[:4]}***{phone[-4:]}"
