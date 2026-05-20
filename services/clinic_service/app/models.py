import uuid
import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Boolean, DateTime, Enum, Text, Float, Integer, ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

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
    staff = "staff"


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

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    clinic_name = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=True)
    logo_url = Column(String(500), nullable=True)
    facility_type = Column(Enum(FacilityType, name="facility_type"), nullable=True)
    ownership_type = Column(Enum(OwnershipType, name="ownership_type"), nullable=True)
    year_established = Column(Integer, nullable=True)
    business_registration_number = Column(String(100), nullable=True)
    region = Column(String(150), nullable=True)
    city = Column(String(150), nullable=True)
    sub_city = Column(String(150), nullable=True)
    woreda = Column(String(150), nullable=True)
    kebele = Column(String(150), nullable=True)
    license_number = Column(String(100), nullable=True)
    license_issue_date = Column(DateTime(timezone=True), nullable=True)
    license_expiry_date = Column(DateTime(timezone=True), nullable=True)
    license_document_path = Column(String(500), nullable=True)
    status = Column(Enum(ClinicStatus, name="clinic_status"), nullable=False, default=ClinicStatus.pending)
    plan_id = Column(UUID(as_uuid=True), nullable=True)  # no FK — cross-service ref
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    members = relationship("ClinicMember", back_populates="clinic", cascade="all, delete-orphan")
    settings = relationship("ClinicSettings", back_populates="clinic", uselist=False, cascade="all, delete-orphan")
    access_requests = relationship("AccessRequest", back_populates="clinic", cascade="all, delete-orphan")
    subscription = relationship("Subscription", back_populates="clinic", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Clinic {self.clinic_name}>"


# ---------- Clinic Members ----------

class ClinicMember(Base):
    __tablename__ = "clinic_members"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    clinic_id = Column(UUID(as_uuid=True), ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)  # cross-service — no FK
    role = Column(Enum(MemberRole, name="member_role"), nullable=False)
    department = Column(String(150), nullable=True)
    status = Column(Enum(MemberStatus, name="member_status"), nullable=False, default=MemberStatus.active)
    invite_state = Column(Enum(InviteState, name="invite_state"), nullable=False, default=InviteState.pending)
    joined_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    clinic = relationship("Clinic", back_populates="members")

    def __repr__(self):
        return f"<ClinicMember clinic={self.clinic_id} user={self.user_id}>"


# ---------- Clinic Settings ----------

class ClinicSettings(Base):
    __tablename__ = "clinic_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    clinic_id = Column(UUID(as_uuid=True), ForeignKey("clinics.id", ondelete="CASCADE"), unique=True, nullable=False)
    model_confidence_threshold = Column(Float, default=0.7, nullable=False)
    notification_preferences = Column(JSONB, nullable=True)
    branding = Column(JSONB, nullable=True)
    language = Column(String(10), default="en", nullable=False)
    timezone = Column(String(50), default="UTC", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    clinic = relationship("Clinic", back_populates="settings")

    def __repr__(self):
        return f"<ClinicSettings clinic={self.clinic_id}>"


# ---------- Access Requests ----------

class AccessRequest(Base):
    __tablename__ = "access_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)  # cross-service
    clinic_id = Column(UUID(as_uuid=True), ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False, index=True)
    license_number = Column(String(100), nullable=True)
    institution = Column(String(255), nullable=True)
    role_requested = Column(String(100), nullable=False)
    department = Column(String(150), nullable=True)
    document_path = Column(String(500), nullable=True)
    status = Column(Enum(AccessRequestStatus, name="access_request_status"), nullable=False, default=AccessRequestStatus.pending)
    review_note = Column(Text, nullable=True)
    reviewed_by = Column(UUID(as_uuid=True), nullable=True, index=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    clinic = relationship("Clinic", back_populates="access_requests")

    def __repr__(self):
        return f"<AccessRequest user={self.user_id} clinic={self.clinic_id}>"


# ---------- Plans ----------

class Plan(Base):
    __tablename__ = "plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    max_seats = Column(Integer, nullable=False)
    max_analyses_per_month = Column(Integer, nullable=False)
    features = Column(JSONB, nullable=True)
    price_monthly = Column(Float, nullable=False)
    price_yearly = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    subscriptions = relationship("Subscription", back_populates="plan")

    def __repr__(self):
        return f"<Plan {self.name}>"


# ---------- Subscriptions ----------

class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    clinic_id = Column(UUID(as_uuid=True), ForeignKey("clinics.id", ondelete="CASCADE"), unique=True, nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(Enum(SubscriptionStatus, name="subscription_status"), nullable=False, default=SubscriptionStatus.trialing)
    seat_limit = Column(Integer, nullable=True)
    current_period_start = Column(DateTime(timezone=True), nullable=True)
    current_period_end = Column(DateTime(timezone=True), nullable=True)
    billing_status = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    clinic = relationship("Clinic", back_populates="subscription")
    plan = relationship("Plan", back_populates="subscriptions")

    def __repr__(self):
        return f"<Subscription clinic={self.clinic_id} plan={self.plan_id}>"
