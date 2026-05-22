"""Invitation timing and activation link helpers."""

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
import os

INVITE_EXPIRE_HOURS = 24


def invite_expires_at(now: datetime | None = None) -> datetime:
    base = now or datetime.now(timezone.utc)
    return base + timedelta(hours=INVITE_EXPIRE_HOURS)


def build_activation_url(token: str) -> str:
    frontend_base = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
    query = urlencode({"token": token})
    return f"{frontend_base}/auth/activate?{query}"


def role_display_name(role: str) -> str:
    labels = {
        "super_admin": "Super Administrator",
        "clinic_admin": "Clinic Administrator",
        "clinician": "Clinician",
    }
    return labels.get(role, role.replace("_", " ").title())
