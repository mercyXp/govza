"""Caller profiles, conversations, calls, messages, summaries, and tool executions."""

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
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class CallerProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "caller_profiles"

    phone_e164: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    masked_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    preferred_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(32), default="en", nullable=False)
    sms_consent_granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sms_consent_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    progress_consent_granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    conversations: Mapped[List["Conversation"]] = relationship(back_populates="caller")


class Conversation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_status_created", "status", "created_at"),
    )

    caller_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("caller_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    primary_service_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("services.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    channel: Mapped[str] = mapped_column(
        String(32), default="twilio_voice", nullable=False
    )  # twilio_voice | local_simulator
    status: Mapped[str] = mapped_column(
        String(32), default="active", nullable=False
    )  # active | completed | escalated | abandoned | failed
    detected_intent: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    language: Mapped[str] = mapped_column(String(32), default="en-US", nullable=False)
    state_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    retrieved_sources_json: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(
        JSON, nullable=True
    )
    turn_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    outcome_status: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    caller: Mapped[Optional["CallerProfile"]] = relationship(back_populates="conversations")
    calls: Mapped[List["Call"]] = relationship(back_populates="conversation")
    messages: Mapped[List["CallMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="CallMessage.sequence_number",
    )
    summary: Mapped[Optional["CallSummary"]] = relationship(
        back_populates="conversation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    tool_executions: Mapped[List["AgentToolExecution"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AgentToolExecution.created_at",
    )


class Call(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "calls"
    __table_args__ = (
        Index("ix_calls_status_started", "status", "started_at"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    twilio_call_sid: Mapped[Optional[str]] = mapped_column(
        String(64), unique=True, nullable=True, index=True
    )
    twilio_session_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    from_number_masked: Mapped[str] = mapped_column(String(32), nullable=False, default="Unknown")
    to_number: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    direction: Mapped[str] = mapped_column(String(24), default="inbound", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="initiated", nullable=False
    )  # initiated | ringing | in_progress | completed | failed | busy | no_answer
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_agent_state: Mapped[str] = mapped_column(
        String(64), default="greeting", nullable=False
    )
    disconnect_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="calls")


class CallMessage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "call_messages"
    __table_args__ = (
        Index("ix_call_messages_conv_seq", "conversation_id", "sequence_number"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)  # user | assistant | system | tool
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    was_interrupted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    spoken_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citations_json: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class CallSummary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "call_summaries"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    identified_service_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    resolution_status: Mapped[str] = mapped_column(
        String(32), default="resolved", nullable=False
    )  # resolved | partial | escalated | unresolved
    next_steps_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    unresolved_questions_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="summary")


class AgentToolExecution(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "agent_tool_executions"
    __table_args__ = (
        Index("ix_tool_exec_conv_tool", "conversation_id", "tool_name"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    arguments_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    result_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="success", nullable=False
    )  # success | error | denied
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    conversation: Mapped["Conversation"] = relationship(back_populates="tool_executions")
