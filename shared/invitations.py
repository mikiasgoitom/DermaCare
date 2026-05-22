"""Invitation timing and activation link helpers."""

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
import os

from shared.role_constants import ROLE_CLINIC_ADMIN, ROLE_CLINICIAN

INVITE_EXPIRE_HOURS = 24


def invite_expires_at(now: datetime | None = None) -> datetime:
    base = now or datetime.now(timezone.utc)
    return base + timedelta(hours=INVITE_EXPIRE_HOURS)


def build_activation_url(token: str) -> str:
    frontend_base = os.getenv("FRONTEND_URL", "http://16.170.250.64:3000").rstrip("/")
    query = urlencode({"token": token})
    return f"{frontend_base}/auth/activate?{query}"


def normalize_invitation_role(role: str | None) -> str:
    """Map stored invitation.role values to canonical role keys."""
    if not role:
        return ROLE_CLINICIAN
    key = role.strip().lower().replace(" ", "_")
    aliases = {
        "administrator": ROLE_CLINIC_ADMIN,
        "clinical_admin": ROLE_CLINIC_ADMIN,
        "clinic_administrator": ROLE_CLINIC_ADMIN,
        "hospital_admin": ROLE_CLINIC_ADMIN,
        "dermatologist": ROLE_CLINICIAN,
    }
    return aliases.get(key, key)


def role_display_name(role: str) -> str:
    canonical = normalize_invitation_role(role)
    labels = {
        "super_admin": "Super Administrator",
        "clinic_admin": "Clinic Administrator",
        "clinician": "Clinician",
    }
    return labels.get(canonical, canonical.replace("_", " ").title())
