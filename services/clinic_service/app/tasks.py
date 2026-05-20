import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery = Celery("clinic_service", broker=REDIS_URL)


@celery.task
def send_invite_email(invitation_id: str, clinic_id: str):
    """Send clinic invite email — prints to stdout for development."""
    print(f"[EMAIL] Clinic invite {invitation_id} for clinic {clinic_id}")


@celery.task
def send_access_request_notification(request_id: str):
    """Send access request notification — prints to stdout for development."""
    print(f"[EMAIL] Access request notification for {request_id}")
