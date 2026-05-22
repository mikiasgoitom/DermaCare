import uuid
import enum
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import (
    String, Boolean, DateTime, Enum, Text, Float, Integer, ForeignKey, text,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db import Base


# ---------- Enums ----------

class FacilityType(str, enum.Enum):
    Clinic = "Clinic"
    Health_Center = "Health_Center"
    Hospital = "Hospital"
    Specialized_Dermatology_Clinic = "Specialized_Dermatology_Clinic"


class OwnershipType(str, enum.Enum):
    Private = "Private"
    Government = "Government"
    NGO = "NGO"
    Faith_based = "Faith_based"


class ClinicStatus(str, enum.Enum):
    active = "active"
    suspended = "suspended"
    pending = "pending"


class MemberRole(str, enum.Enum):
    clinic_admin = "clinic_admin"
    clinician = "clinician"


class MemberStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    suspended = "suspended"


class InviteState(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    expired = "expired"


class AccessRequestStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    cancelled = "cancelled"
    past_due = "past_due"
    trialing = "trialing"


# ---------- Clinics ----------

class Clinic(Base):
    __tablename__ = "clinics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    clinic_name: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    facility_type: Mapped[Optional[FacilityType]] = mapped_column(
        Enum(FacilityType, name="facility_type"), nullable=True
    )
    ownership_type: Mapped[Optional[OwnershipType]] = mapped_column(
        Enum(OwnershipType, name="ownership_type"), nullable=True
    )
    year_established: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    business_registration_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    sub_city: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    woreda: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    kebele: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    license_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    license_issue_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    license_expiry_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    license_document_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[ClinicStatus] = mapped_column(
        Enum(ClinicStatus, name="clinic_status"),
        nullable=False,
        default=ClinicStatus.pending,
    )
    plan_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    members: Mapped[List["ClinicMember"]] = relationship(
        "ClinicMember", back_populates="clinic", cascade="all, delete-orphan"
    )
    settings: Mapped[Optional["ClinicSettings"]] = relationship(
        "ClinicSettings", back_populates="clinic", uselist=False, cascade="all, delete-orphan"
    )
    access_requests: Mapped[List["AccessRequest"]] = relationship(
        "AccessRequest", back_populates="clinic", cascade="all, delete-orphan"
    )
    subscription: Mapped[Optional["Subscription"]] = relationship(
        "Subscription", back_populates="clinic", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Clinic {self.clinic_name}>"


# ---------- Clinic Members ----------

class ClinicMember(Base):
    __tablename__ = "clinic_members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    clinic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clinics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    department: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    status: Mapped[MemberStatus] = mapped_column(
        Enum(MemberStatus, name="member_status"),
        nullable=False,
        default=MemberStatus.active,
    )
    invite_state: Mapped[InviteState] = mapped_column(
        Enum(InviteState, name="invite_state"),
        nullable=False,
        default=InviteState.pending,
    )
    joined_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    clinic: Mapped["Clinic"] = relationship("Clinic", back_populates="members")

    def __repr__(self):
        return f"<ClinicMember clinic={self.clinic_id} user={self.user_id}>"


# ---------- Clinic Settings ----------

class ClinicSettings(Base):
    __tablename__ = "clinic_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    clinic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clinics.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    model_confidence_threshold: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    notification_preferences: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    branding: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    clinic: Mapped["Clinic"] = relationship("Clinic", back_populates="settings")

    def __repr__(self):
        return f"<ClinicSettings clinic={self.clinic_id}>"


# ---------- Access Requests ----------

class AccessRequest(Base):
    __tablename__ = "access_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    clinic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clinics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    license_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    institution: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role_requested: Mapped[str] = mapped_column(String(100), nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    document_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[AccessRequestStatus] = mapped_column(
        Enum(AccessRequestStatus, name="access_request_status"),
        nullable=False,
        default=AccessRequestStatus.pending,
    )
    review_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    clinic: Mapped["Clinic"] = relationship("Clinic", back_populates="access_requests")
    user = relationship("User", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])

    def __repr__(self):
        return f"<AccessRequest user={self.user_id} clinic={self.clinic_id}>"


# ---------- Plans ----------

class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    max_seats: Mapped[int] = mapped_column(Integer, nullable=False)
    max_analyses_per_month: Mapped[int] = mapped_column(Integer, nullable=False)
    features: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    price_monthly: Mapped[float] = mapped_column(Float, nullable=False)
    price_yearly: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    subscriptions: Mapped[List["Subscription"]] = relationship("Subscription", back_populates="plan")

    def __repr__(self):
        return f"<Plan {self.name}>"


# ---------- Subscriptions ----------

class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    clinic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clinics.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    plan_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("plans.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[SubscriptionStatus] = mapped_column(
        Enum(SubscriptionStatus, name="subscription_status"),
        nullable=False,
        default=SubscriptionStatus.trialing,
    )
    seat_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_period_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    current_period_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    billing_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    clinic: Mapped["Clinic"] = relationship("Clinic", back_populates="subscription")
    plan: Mapped[Optional["Plan"]] = relationship("Plan", back_populates="subscriptions")

    def __repr__(self):
        return f"<Subscription clinic={self.clinic_id} plan={self.plan_id}>"
