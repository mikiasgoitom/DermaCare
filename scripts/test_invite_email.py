#!/usr/bin/env python3
"""Send a test invitation email using current .env SMTP settings.

Usage (from project root):
  python scripts/test_invite_email.py <invitation_id>
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from shared.invite_delivery import deliver_invitation_email, InviteEmailError  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_invite_email.py <invitation_uuid>")
        sys.exit(1)

    invitation_id = sys.argv[1]
    print(f"SMTP_HOST={os.getenv('SMTP_HOST')!r}")
    print(f"FRONTEND_URL={os.getenv('FRONTEND_URL')!r}")
    try:
        deliver_invitation_email(invitation_id)
        print("OK: email sent (or logged in dev mode).")
    except InviteEmailError as exc:
        print(f"FAILED: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
