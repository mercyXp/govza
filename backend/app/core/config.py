"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Any, List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for GovZa Voice backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "GovZa Voice"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Security
    secret_key: str = Field(
        default="dev-insecure-secret-change-in-production-min-32-chars",
        min_length=16,
    )
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    rate_limit_per_minute: int = 60

    # Database
    database_url: str = "sqlite:///./govza_local.db"
    enable_pgvector: bool = False

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: Any) -> str:
        if value is None:
            return "sqlite:///./govza_local.db"
        cleaned = str(value).strip().strip('"').strip("'").strip()
        if not cleaned:
            return "sqlite:///./govza_local.db"
        if cleaned.startswith("postgres://"):
            cleaned = "postgresql+psycopg://" + cleaned[len("postgres://"):]
        elif cleaned.startswith("postgresql://"):
            cleaned = "postgresql+psycopg://" + cleaned[len("postgresql://"):]
        return cleaned

    # Initial Admin Bootstrap
    admin_email: str = "admin@govza.example"
    admin_initial_password: str = ""
    admin_full_name: str = "GovZa Super Admin"

    # AI Provider
    ai_provider: str = "openai"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_embedding_model: str = "text-embedding-3-small"
    ai_base_url: str = ""
    ai_temperature: float = 0.3
    ai_max_tokens: int = 500

    # Twilio Voice & SMS
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    twilio_messaging_service_sid: str = ""
    twilio_webhook_base_url: str = ""
    twilio_websocket_url: str = ""
    twilio_validate_signature: bool = True
    twilio_tts_provider: str = "ElevenLabs"
    twilio_tts_voice: str = "Jessica"
    twilio_transcription_provider: str = "Deepgram"
    twilio_speech_model: str = "nova-2-general"
    twilio_language: str = "en-US"

    # Agent Defaults
    agent_default_greeting: str = (
        "Hello, welcome to GovZa. I'm your government-services assistant. "
        "I can help you understand services such as business registration and tax registration. "
        "What would you like help with today?"
    )
    agent_max_turns: int = 30
    outbound_demo_max_seconds: int = 300
    outbound_demo_rate_limit: str = "2/minute;5/hour"
    outbound_demo_per_phone_hourly_limit: int = 2
    demo_call_passcode: str = ""
    data_retention_days: int = 90

    @property
    def cors_origins(self) -> List[str]:
        origins = [o.strip() for o in self.allowed_origins.split(",") if o.strip()]
        if self.frontend_url and self.frontend_url not in origins:
            origins.append(self.frontend_url)
        return origins

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def twilio_voice_configured(self) -> bool:
        return bool(
            self.twilio_account_sid
            and self.twilio_auth_token
            and self.twilio_phone_number
        )

    @property
    def twilio_sms_configured(self) -> bool:
        return bool(
            self.twilio_account_sid
            and self.twilio_auth_token
            and (self.twilio_phone_number or self.twilio_messaging_service_sid)
        )

    @property
    def ai_configured(self) -> bool:
        if self.ai_provider == "openai":
            return bool(self.openai_api_key)
        if self.ai_provider == "gemini":
            return bool(self.gemini_api_key)
        if self.ai_provider == "anthropic":
            return bool(self.anthropic_api_key)
        if self.ai_provider == "openai_compatible":
            return bool(self.ai_base_url)
        return bool(self.openai_api_key or self.gemini_api_key or self.anthropic_api_key)


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
