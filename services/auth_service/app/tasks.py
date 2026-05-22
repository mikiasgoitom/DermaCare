import os

from celery import Celery

from shared.invite_delivery import deliver_invitation_email

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery = Celery("auth_service", broker=REDIS_URL)


@celery.task
def send_password_reset_email(user_id: str, reset_token: str):
    """Send password reset email — prints to stdout for development."""
    print(f"[EMAIL] Password reset for {user_id}: token={reset_token}")


@celery.task
def send_welcome_email(user_id: str):
    """Send welcome email — prints to stdout for development."""
    print(f"[EMAIL] Welcome email for {user_id}")


@celery.task
def send_invite_email(invitation_id: str):
    """Send invitation activation email (async worker)."""
    deliver_invitation_email(invitation_id)
