"""Pydantic schemas for GovZa Voice API."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, List, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    last_login_at: Optional[datetime] = None


class UserCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    role_name: str = Field(pattern="^(super_admin|admin|support_agent)$")


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    email: EmailStr
    reset_token: str
    new_password: str = Field(min_length=8, max_length=128)


# --- Institutions & Services ---
class InstitutionCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=200)
    short_name: str = Field(min_length=2, max_length=64)
    description: Optional[str] = None
    official_website: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    headquarters_address: Optional[str] = None


class InstitutionUpdate(BaseModel):
    name: Optional[str] = None
    short_name: Optional[str] = None
    description: Optional[str] = None
    official_website: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    headquarters_address: Optional[str] = None
    is_active: Optional[bool] = None


class ServiceRequirementIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str
    step_number: int = Field(default=1, ge=1)
    sort_order: int = Field(default=1, ge=1)
    is_mandatory: bool = True
    applies_to: Optional[str] = None
    source_url: Optional[str] = None
    verification_status: str = "verified"


class ServiceDocumentIn(BaseModel):
    document_name: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None
    is_mandatory: bool = True
    applicable_condition: Optional[str] = None
    sort_order: int = Field(default=1, ge=1)
    source_url: Optional[str] = None


class ServiceFeeIn(BaseModel):
    fee_name: str = Field(min_length=2, max_length=200)
    fee_category: str = "statutory"
    amount: Optional[Decimal] = None
    currency: str = "ZMW"
    fee_notes: Optional[str] = None
    is_variable: bool = False
    verification_status: str = Field(default="unverified", pattern="^(verified|unverified|outdated)$")
    source_url: Optional[str] = None


class ServiceCreate(BaseModel):
    institution_id: str
    slug: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    description: str
    plain_language_summary: Optional[str] = None
    eligibility: Optional[str] = None
    procedure_summary: Optional[str] = None
    estimated_processing_time: Optional[str] = None
    official_website: Optional[str] = None
    official_application_link: Optional[str] = None
    contact_information: Optional[str] = None
    notes_and_limitations: Optional[str] = None
    verification_status: str = Field(default="pending_review", pattern="^(verified|unverified|pending_review|outdated)$")
    is_published: bool = False
    next_review_date: Optional[date] = None
    requirements: List[ServiceRequirementIn] = []
    documents: List[ServiceDocumentIn] = []
    fees: List[ServiceFeeIn] = []


class ServiceUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    plain_language_summary: Optional[str] = None
    eligibility: Optional[str] = None
    procedure_summary: Optional[str] = None
    estimated_processing_time: Optional[str] = None
    official_website: Optional[str] = None
    official_application_link: Optional[str] = None
    contact_information: Optional[str] = None
    notes_and_limitations: Optional[str] = None
    verification_status: Optional[str] = Field(default=None, pattern="^(verified|unverified|pending_review|outdated)$")
    is_published: Optional[bool] = None
    next_review_date: Optional[date] = None


# --- Knowledge ---
class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    category: str = "guidance"
    raw_content: str = Field(min_length=10)
    source_url: Optional[str] = None
    institution_id: Optional[str] = None
    service_id: Optional[str] = None
    verification_status: str = Field(default="pending_review", pattern="^(verified|unverified|pending_review|outdated)$")
    is_published: bool = False


class KnowledgeDocumentUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    raw_content: Optional[str] = None
    source_url: Optional[str] = None
    verification_status: Optional[str] = Field(default=None, pattern="^(verified|unverified|pending_review|outdated)$")
    is_published: Optional[bool] = None
    next_review_date: Optional[date] = None


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2)
    institution_code: Optional[str] = None
    verified_only: bool = False
    top_k: int = Field(default=5, ge=1, le=20)


# --- Support Cases ---
class SupportCaseCreate(BaseModel):
    issue_category: str = Field(min_length=2, max_length=100)
    summary: str = Field(min_length=5)
    institution_id: Optional[str] = None
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    caller_contact: Optional[str] = None


class SupportCaseUpdate(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(open|in_progress|awaiting_information|resolved|closed)$")
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|urgent)$")
    assigned_to_user_id: Optional[str] = None


class SupportCaseNoteCreate(BaseModel):
    note_text: str = Field(min_length=1, max_length=2000)


# --- Simulator ---
class SimulateStartRequest(BaseModel):
    caller_phone: Optional[str] = None


class SimulateTurnRequest(BaseModel):
    conversation_id: str
    utterance: str = Field(min_length=1)


class SimulateInterruptRequest(BaseModel):
    conversation_id: str
    utterance_until_interrupt: str


class SimulateEndRequest(BaseModel):
    conversation_id: str


# --- Settings ---
class AgentSettingsUpdate(BaseModel):
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    greeting: Optional[str] = None
    voice: Optional[str] = None
    tts_provider: Optional[str] = None
    transcription_provider: Optional[str] = None
    language: Optional[str] = None
    max_turns: Optional[int] = Field(default=None, ge=5, le=100)
    escalation_enabled: Optional[bool] = None
    sms_require_consent: Optional[bool] = None
    custom_instructions: Optional[str] = None


class OutboundCallRequest(BaseModel):
    phone_number: str = Field(min_length=7, max_length=32)
    consent_granted: bool = False
    passcode: Optional[str] = Field(default=None, max_length=64)

