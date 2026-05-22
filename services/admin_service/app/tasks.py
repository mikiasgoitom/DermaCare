import os
import uuid
from datetime import datetime, timezone

from celery import Celery
from sqlalchemy import create_engine
from sqlalchemy.orm import Session as SyncSession, sessionmaker

from shared.invite_delivery import InviteEmailError, deliver_invitation_email

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery = Celery("admin_service", broker=REDIS_URL)


def _get_sync_session() -> SyncSession:
    """Create a synchronous SQLAlchemy session for use in Celery tasks."""
    db_url = os.getenv("DATABASE_URL", "")
    sync_url = db_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    engine = create_engine(sync_url)
    session_factory = sessionmaker(bind=engine)
    return session_factory()


@celery.task
def send_invite_email(invitation_id: str):
    """Send invitation activation email (async worker)."""
    deliver_invitation_email(invitation_id)


def queue_invite_email(invitation_id: str) -> None:
    """Deliver invite email synchronously after the DB transaction commits."""
    try:
        deliver_invitation_email(invitation_id)
    except InviteEmailError:
        raise
    except Exception as exc:
        raise InviteEmailError(str(exc)) from exc


@celery.task
def log_audit_event(
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str = None,
    clinic_id: str = None,
    metadata: dict = None,
):
    """Insert an audit log entry into the database."""
    from app.models import AuditLog

    session = _get_sync_session()
    try:
        log_entry = AuditLog(
            id=uuid.uuid4(),
            actor_id=actor_id,
            actor_role=None,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            clinic_id=clinic_id,
            metadata_=metadata,
            created_at=datetime.now(timezone.utc),
        )
        session.add(log_entry)
        session.commit()
        print(f"[AUDIT] {action} on {resource_type}/{resource_id} by {actor_id}")
    except Exception as e:
        session.rollback()
        print(f"[AUDIT] Error logging audit event: {e}")
        raise
    finally:
        session.close()
