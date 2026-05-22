import logging
import os

from celery import Celery

from shared.invite_delivery import InviteEmailError, deliver_invitation_email

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery = Celery("clinic_service", broker=REDIS_URL)


@celery.task
def send_invite_email(invitation_id: str, clinic_id: str | None = None):
    """Send clinic invite email (async worker). clinic_id is kept for API compatibility."""
    deliver_invitation_email(invitation_id)


@celery.task
def send_access_request_notification(request_id: str):
    """Send access request notification — prints to stdout for development."""
    print(f"[EMAIL] Access request notification for {request_id}")


def queue_invite_email(invitation_id: str, clinic_id: str | None = None) -> None:
    """Deliver invite email synchronously after the DB transaction commits."""
    try:
        deliver_invitation_email(invitation_id)
    except InviteEmailError:
        raise
    except Exception as exc:
        logger.exception("[INVITE] Unexpected error for invitation %s", invitation_id)
        raise InviteEmailError(str(exc)) from exc
