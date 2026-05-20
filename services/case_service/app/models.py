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

class CaseStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"
    reviewed = "reviewed"


class RiskLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class ReportType(str, enum.Enum):
    pdf = "pdf"
    json = "json"


class ReviewStatus(str, enum.Enum):
    reviewed = "reviewed"
    flagged = "flagged"
    follow_up_required = "follow_up_required"


class FeedbackStatus(str, enum.Enum):
    pending = "pending"
    reviewed = "reviewed"
    resolved = "resolved"


# ---------- Analysis Cases ----------

class AnalysisCase(Base):
    __tablename__ = "analysis_cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    clinic_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    clinician_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    status = Column(Enum(CaseStatus, name="case_status"), nullable=False, default=CaseStatus.pending)
    predicted_condition = Column(String(255), nullable=True)
    confidence_score = Column(Float, nullable=True)
    risk_level = Column(Enum(RiskLevel, name="risk_level"), nullable=True)
    iqa_score = Column(Float, nullable=True)
    iqa_passed = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    images = relationship("AnalysisImage", back_populates="case", cascade="all, delete-orphan")
    predictions = relationship("AnalysisPrediction", back_populates="case", cascade="all, delete-orphan")
    report = relationship("AnalysisReport", back_populates="case", uselist=False, cascade="all, delete-orphan")
    reviews = relationship("CaseReview", back_populates="case", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="case")

    def __repr__(self):
        return f"<AnalysisCase {self.id} status={self.status}>"


# ---------- Analysis Images ----------

class AnalysisImage(Base):
    __tablename__ = "analysis_images"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    case_id = Column(UUID(as_uuid=True), ForeignKey("analysis_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    file_key = Column(String(500), unique=True, nullable=False)
    mime_type = Column(String(100), nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    quality_metadata = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    case = relationship("AnalysisCase", back_populates="images")

    def __repr__(self):
        return f"<AnalysisImage case={self.case_id} key={self.file_key}>"


# ---------- Analysis Predictions ----------

class AnalysisPrediction(Base):
    __tablename__ = "analysis_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    case_id = Column(UUID(as_uuid=True), ForeignKey("analysis_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = Column(Integer, nullable=False)
    class_name = Column(String(255), nullable=False)
    confidence = Column(Float, nullable=False)
    bounding_box = Column(JSONB, nullable=True)
    rank = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    case = relationship("AnalysisCase", back_populates="predictions")

    def __repr__(self):
        return f"<AnalysisPrediction case={self.case_id} rank={self.rank}>"


# ---------- Analysis Reports ----------

class AnalysisReport(Base):
    __tablename__ = "analysis_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    case_id = Column(UUID(as_uuid=True), ForeignKey("analysis_cases.id", ondelete="CASCADE"), unique=True, nullable=False)
    report_type = Column(Enum(ReportType, name="report_type"), nullable=False, default=ReportType.pdf)
    storage_path = Column(String(500), nullable=False)
    generated_at = Column(DateTime(timezone=True), nullable=True)
    generated_by = Column(UUID(as_uuid=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    case = relationship("AnalysisCase", back_populates="report")

    def __repr__(self):
        return f"<AnalysisReport case={self.case_id}>"


# ---------- Case Reviews ----------

class CaseReview(Base):
    __tablename__ = "case_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    case_id = Column(UUID(as_uuid=True), ForeignKey("analysis_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    status = Column(Enum(ReviewStatus, name="review_status"), nullable=False)
    clinical_notes = Column(Text, nullable=True)
    secondary_review_requested = Column(Boolean, default=False, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    case = relationship("AnalysisCase", back_populates="reviews")

    def __repr__(self):
        return f"<CaseReview case={self.case_id} status={self.status}>"


# ---------- Feedback ----------

class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    clinician_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    clinic_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    case_id = Column(UUID(as_uuid=True), ForeignKey("analysis_cases.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(100), nullable=False)
    rating = Column(Integer, nullable=False)
    message = Column(Text, nullable=False)
    is_anonymous = Column(Boolean, default=False, nullable=False)
    status = Column(Enum(FeedbackStatus, name="feedback_status"), nullable=False, default=FeedbackStatus.pending)
    admin_response = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    case = relationship("AnalysisCase", back_populates="feedback")

    def __repr__(self):
        return f"<Feedback clinician={self.clinician_id} category={self.category}>"
