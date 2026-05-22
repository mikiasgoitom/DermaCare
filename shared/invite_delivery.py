"""Load invitations from the database and deliver activation emails."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session as SyncSession, sessionmaker

from shared.email_service import send_invitation_email
from shared.invitations import INVITE_EXPIRE_HOURS, build_activation_url

logger = logging.getLogger(__name__)


def _sync_session() -> SyncSession:
    db_url = os.getenv("DATABASE_URL", "")
    sync_url = db_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    engine = create_engine(sync_url)
    return sessionmaker(bind=engine)()


def deliver_invitation_email(invitation_id: str) -> bool:
    """
    Send the activation email for an invitation row.
    Returns True when sent (or logged in dev mode), False when skipped or failed.
    """
    session = _sync_session()
    try:
        row = session.execute(
            text(
                """
                SELECT
                    i.id,
                    i.email,
                    i.role,
                    i.token,
                    i.expires_at,
                    i.accepted_at,
                    c.clinic_name,
                    c.display_name,
                    inviter.full_name AS invited_by_name
                FROM invitations i
                LEFT JOIN clinics c ON c.id = i.clinic_id
                LEFT JOIN users inviter ON inviter.id = i.invited_by
                WHERE i.id = :id
                """
            ),
            {"id": invitation_id},
        ).mappings().first()

        if not row:
            logger.warning("[INVITE] Invitation %s not found", invitation_id)
            return False

        if row["accepted_at"]:
            logger.info("[INVITE] Invitation %s already accepted; skip email", invitation_id)
            return False

        expires_at = row["expires_at"]
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at and expires_at < datetime.now(timezone.utc):
            logger.warning("[INVITE] Invitation %s expired; skip email", invitation_id)
            return False

        clinic_name = row["display_name"] or row["clinic_name"]
        activation_url = build_activation_url(row["token"])

        send_invitation_email(
            recipient_email=row["email"],
            role=row["role"],
            activation_url=activation_url,
            expires_hours=INVITE_EXPIRE_HOURS,
            clinic_name=clinic_name,
            invited_by_name=row["invited_by_name"],
        )
        return True
    except Exception:
        logger.exception("[INVITE] Failed to send invitation %s", invitation_id)
        return False
    finally:
        session.close()
