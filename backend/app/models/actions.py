"""Action models: service journeys, SMS messages, support cases, callback requests."""

import uuid
from datetime import datetime
from typing import Any, List, Optional
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ServiceJourney(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "service_journeys"

    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    caller_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("caller_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32), default="in_progress", nullable=False
    )  # in_progress | completed | paused
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    checklist_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    progress_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    steps: Mapped[List["JourneyStep"]] = relationship(
        back_populates="journey",
        cascade="all, delete-orphan",
        order_by="JourneyStep.step_number",
    )


class JourneyStep(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "journey_steps"

    journey_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("service_journeys.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    journey: Mapped["ServiceJourney"] = relationship(back_populates="steps")


class SmsMessage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sms_messages"
    __table_args__ = (
        Index("ix_sms_status_created", "status", "created_at"),
    )

    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    caller_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("caller_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    recipient_e164: Mapped[str] = mapped_column(String(32), nullable=False)
    recipient_masked: Mapped[str] = mapped_column(String(32), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    twilio_message_sid: Mapped[Optional[str]] = mapped_column(
        String(64), unique=True, nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), default="queued", nullable=False
    )  # queued | sent | delivered | undelivered | failed | unconfigured
    error_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class SupportCase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "support_cases"
    __table_args__ = (
        Index("ix_cases_status_priority", "status", "priority"),
    )

    case_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    institution_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    assigned_to_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    caller_contact_masked: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    caller_contact_e164: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    issue_category: Mapped[str] = mapped_column(String(100), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(
        String(24), default="medium", nullable=False
    )  # low | medium | high | urgent
    status: Mapped[str] = mapped_column(
        String(32), default="open", nullable=False
    )  # open | in_progress | awaiting_information | resolved | closed

    notes: Mapped[List["SupportCaseNote"]] = relationship(
        back_populates="support_case",
        cascade="all, delete-orphan",
        order_by="SupportCaseNote.created_at",
    )


class SupportCaseNote(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "support_case_notes"

    support_case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("support_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    note_text: Mapped[str] = mapped_column(Text, nullable=False)

    support_case: Mapped["SupportCase"] = relationship(back_populates="notes")


class CallbackRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "callback_requests"

    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    phone_e164: Mapped[str] = mapped_column(String(32), nullable=False)
    phone_masked: Mapped[str] = mapped_column(String(32), nullable=False)
    preferred_window: Mapped[str] = mapped_column(String(120), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending_staff_review", nullable=False
    )  # pending_staff_review | scheduled | completed | cancelled
