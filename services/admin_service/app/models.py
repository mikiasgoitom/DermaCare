import uuid
import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, DateTime, Enum, Text, ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from shared.db import Base


# ---------- Enums ----------

class RolloutState(str, enum.Enum):
    staging = "staging"
    active = "active"
    retired = "retired"


class ExportStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


# ---------- Audit Logs ----------

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    actor_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    actor_role = Column(String(100), nullable=True)
    action = Column(String(255), nullable=False)
    resource_type = Column(String(150), nullable=False)
    resource_id = Column(UUID(as_uuid=True), nullable=True)
    clinic_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<AuditLog actor={self.actor_id} action={self.action}>"


# ---------- Model Versions ----------

class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    version_name = Column(String(100), nullable=False)
    model_file = Column(String(500), nullable=False)
    environment = Column(String(50), nullable=True)
    rollout_state = Column(Enum(RolloutState, name="rollout_state"), nullable=False, default=RolloutState.staging)
    metrics = Column(JSONB, nullable=True)
    deployed_at = Column(DateTime(timezone=True), nullable=True)
    deployed_by = Column(UUID(as_uuid=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<ModelVersion {self.version_name} state={self.rollout_state}>"


# ---------- Report Exports ----------

class ReportExport(Base):
    __tablename__ = "report_exports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    requested_by = Column(UUID(as_uuid=True), nullable=False, index=True)
    clinic_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    report_type = Column(String(100), nullable=False)
    status = Column(Enum(ExportStatus, name="export_status"), nullable=False, default=ExportStatus.pending)
    file_path = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    requested_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<ReportExport {self.report_type} status={self.status}>"


# ---------- System Settings ----------

class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default="gen_random_uuid()")
    key = Column(String(255), unique=True, nullable=False, index=True)
    value = Column(JSONB, nullable=True)
    description = Column(Text, nullable=True)
    updated_by = Column(UUID(as_uuid=True), nullable=True, index=True)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<SystemSetting key={self.key}>"
