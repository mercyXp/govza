"""Government institutions, services, requirements, documents, and fees models."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Institution(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "institutions"

    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    short_name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    official_website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    headquarters_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    services: Mapped[List["GovernmentService"]] = relationship(
        back_populates="institution",
        cascade="all, delete-orphan",
    )


class GovernmentService(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "services"
    __table_args__ = (
        UniqueConstraint("institution_id", "slug", name="uq_institution_service_slug"),
        Index("ix_services_published_verification", "is_published", "verification_status"),
    )

    institution_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slug: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    plain_language_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    eligibility: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    procedure_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_processing_time: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    official_website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    official_application_link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    contact_information: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes_and_limitations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Verification & publishing
    verification_status: Mapped[str] = mapped_column(
        String(32), default="pending_review", nullable=False
    )  # verified | unverified | pending_review | outdated
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_review_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verified_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    institution: Mapped["Institution"] = relationship(back_populates="services")
    requirements: Mapped[List["ServiceRequirement"]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceRequirement.sort_order",
    )
    documents: Mapped[List["ServiceDocument"]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceDocument.sort_order",
    )
    fees: Mapped[List["ServiceFee"]] = relationship(
        back_populates="service",
        cascade="all, delete-orphan",
    )


class ServiceRequirement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "service_requirements"

    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    step_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    applies_to: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="verified", nullable=False
    )

    service: Mapped["GovernmentService"] = relationship(back_populates="requirements")


class ServiceDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "service_documents"

    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    applicable_condition: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    service: Mapped["GovernmentService"] = relationship(back_populates="documents")


class ServiceFee(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "service_fees"

    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    fee_name: Mapped[str] = mapped_column(String(200), nullable=False)
    fee_category: Mapped[str] = mapped_column(String(100), nullable=False, default="statutory")
    amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="ZMW", nullable=False)
    fee_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_variable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", nullable=False
    )  # verified | unverified | outdated
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    service: Mapped["GovernmentService"] = relationship(back_populates="fees")
