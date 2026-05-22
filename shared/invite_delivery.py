"""Load invitations from the database and deliver activation emails."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session as SyncSession, sessionmaker

from shared.email_service import send_invitation_email
from shared.invitations import (
    INVITE_EXPIRE_HOURS,
    build_activation_url,
    normalize_invitation_role,
)

logger = logging.getLogger(__name__)


class InviteEmailError(Exception):
    """Invitation row is valid but the email could not be sent."""


def _sync_session() -> SyncSession:
    db_url = os.getenv("DATABASE_URL", "")
    if not db_url:
        raise InviteEmailError("DATABASE_URL is not configured")
    sync_url = db_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    try:
        engine = create_engine(sync_url, pool_pre_ping=True)
    except Exception as exc:
        raise InviteEmailError(f"Database engine error: {exc}") from exc
    return sessionmaker(bind=engine)()


def deliver_invitation_email(invitation_id: str) -> None:
    """
    Send the activation email for an invitation row.
    Raises InviteEmailError when the invite cannot be emailed.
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
            raise InviteEmailError(f"Invitation {invitation_id} not found")

        if row["accepted_at"]:
            raise InviteEmailError("Invitation was already accepted")

        expires_at = row["expires_at"]
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at and expires_at < datetime.now(timezone.utc):
            raise InviteEmailError("Invitation link has expired")

        clinic_name = row["display_name"] or row["clinic_name"]
        activation_url = build_activation_url(row["token"])

        logger.info(
            "[INVITE] Sending activation email to %s (invitation=%s)",
            row["email"],
            invitation_id,
        )
        role_key = normalize_invitation_role(row["role"])
        logger.info(
            "[INVITE] role=%s institution=%s",
            role_key,
            clinic_name or "(none)",
        )
        send_invitation_email(
            recipient_email=row["email"],
            role=role_key,
            activation_url=activation_url,
            expires_hours=INVITE_EXPIRE_HOURS,
            clinic_name=clinic_name,
        )
        logger.info("[INVITE] Sent activation email to %s", row["email"])
    except InviteEmailError:
        raise
    except RuntimeError as exc:
        raise InviteEmailError(str(exc)) from exc
    except Exception as exc:
        logger.exception("[INVITE] Failed to send invitation %s", invitation_id)
        raise InviteEmailError(str(exc)) from exc
    finally:
        session.close()
