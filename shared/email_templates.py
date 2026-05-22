"""HTML email layouts aligned with the DermaCare frontend theme."""

from __future__ import annotations

import html
from typing import Optional

# Frontend palette (login / activate / onboarding)
NAVY = "#0b1f3a"
NAVY_MID = "#0d2a4a"
NAVY_DEEP = "#061a30"
INK = "#0d2444"
INK_SOFT = "#0f2744"
TEAL = "#0d9488"
TEAL_BRIGHT = "#00d4b4"
CYAN = "#06b6d4"
SURFACE = "#f4f7fb"
CARD = "#ffffff"
MUTED = "#64748b"
MUTED_LIGHT = "#94a3b8"
BORDER = "#e2e8f0"
ACCENT_BG = "#f0f6ff"


def _esc(value: Optional[str]) -> str:
    return html.escape(value or "", quote=True)


def _layout(*, preheader: str, hero_title: str, hero_subtitle: str, body_html: str) -> str:
    preheader_safe = _esc(preheader)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="color-scheme" content="light" />
  <meta name="supported-color-schemes" content="light" />
  <title>DermaCare</title>
  <!--[if mso]>
  <style type="text/css">
    body, table, td {{ font-family: Arial, Helvetica, sans-serif !important; }}
  </style>
  <![endif]-->
</head>
<body style="margin:0;padding:0;background-color:{SURFACE};font-family:'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;-webkit-font-smoothing:antialiased;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">
    {preheader_safe}
  </div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:{SURFACE};padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:560px;">
          <!-- Header -->
          <tr>
            <td style="border-radius:16px 16px 0 0;overflow:hidden;padding:0;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"
                style="background:linear-gradient(160deg,{NAVY} 0%,{NAVY_MID} 60%,{NAVY_DEEP} 100%);">
                <tr>
                  <td style="padding:28px 32px 24px;">
                    <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td style="vertical-align:middle;padding-right:12px;">
                          <div style="width:40px;height:40px;border-radius:12px;background:linear-gradient(135deg,#2dd4bf,{CYAN});text-align:center;line-height:40px;font-size:18px;font-weight:800;color:#ffffff;">
                            D
                          </div>
                        </td>
                        <td style="vertical-align:middle;">
                          <p style="margin:0;font-size:18px;font-weight:700;color:#ffffff;letter-spacing:-0.02em;">DermaCare</p>
                          <p style="margin:4px 0 0;font-size:10px;font-weight:600;color:rgba(0,212,180,0.65);letter-spacing:0.2em;text-transform:uppercase;">Clinical Portal</p>
                        </td>
                      </tr>
                    </table>
                    <h1 style="margin:24px 0 8px;font-size:26px;font-weight:700;color:#ffffff;line-height:1.25;letter-spacing:-0.03em;">
                      {_esc(hero_title)}
                    </h1>
                    <p style="margin:0;font-size:14px;line-height:1.6;color:rgba(148,216,240,0.9);">
                      {_esc(hero_subtitle)}
                    </p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <!-- Body card -->
          <tr>
            <td style="background-color:{CARD};border:1px solid {BORDER};border-top:none;border-radius:0 0 16px 16px;padding:32px;box-shadow:0 4px 24px rgba(11,31,58,0.06);">
              {body_html}
            </td>
          </tr>
          <!-- Footer -->
          <tr>
            <td style="padding:24px 8px 0;text-align:center;">
              <p style="margin:0 0 6px;font-size:12px;color:{MUTED_LIGHT};">
                AI-assisted dermatology screening for clinical teams
              </p>
              <p style="margin:0;font-size:11px;color:{MUTED_LIGHT};">
                &copy; DermaCare &middot; This is an automated message, please do not reply.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_invitation_email(
    *,
    recipient_email: str,
    role_label: str,
    activation_url: str,
    expires_hours: int,
    clinic_name: Optional[str],
    invited_by_name: Optional[str],
) -> tuple[str, str, str]:
    clinic_part = f" at {_esc(clinic_name)}" if clinic_name else ""
    inviter_line = (
        f"<strong>{_esc(invited_by_name)}</strong> has invited you"
        if invited_by_name
        else "You have been invited"
    )

    subject = f"Activate your DermaCare account — {role_label}"
    if clinic_name:
        subject = f"{subject} ({clinic_name})"

    text_body = "\n".join(
        [
            "Hello,",
            "",
            f"{invited_by_name or 'Your administrator'} invited you to join DermaCare as a {role_label}"
            + (f" at {clinic_name}" if clinic_name else "")
            + ".",
            "",
            "Activate your account and set your password:",
            activation_url,
            "",
            f"This secure link expires in {expires_hours} hours.",
            "",
            "If you did not expect this invitation, you can ignore this email.",
            "",
            "— DermaCare Clinical Portal",
        ]
    )

    invite_card = f"""
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"
      style="margin:0 0 24px;background:{ACCENT_BG};border:1px solid rgba(13,36,68,0.12);border-radius:12px;">
      <tr>
        <td style="padding:16px 18px;">
          <p style="margin:0 0 4px;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.12em;color:{MUTED};">Invitation</p>
          <p style="margin:0;font-size:14px;font-weight:700;color:{INK};">{_esc(recipient_email)}</p>
          <p style="margin:6px 0 0;font-size:12px;color:{MUTED};">
            <span style="display:inline-block;padding:2px 8px;border-radius:6px;background:rgba(13,148,136,0.12);color:{TEAL};font-weight:600;">{_esc(role_label)}</span>
            {f'&nbsp;&middot;&nbsp;{_esc(clinic_name)}' if clinic_name else ''}
          </p>
        </td>
      </tr>
    </table>
    """

    body_html = f"""
    <p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:{INK_SOFT};">
      Hello,
    </p>
    <p style="margin:0 0 20px;font-size:15px;line-height:1.65;color:{INK_SOFT};">
      {inviter_line} to join <strong style="color:{INK};">DermaCare</strong> as a
      <strong style="color:{INK};">{_esc(role_label)}</strong>{clinic_part}.
    </p>
    {invite_card}
    <p style="margin:0 0 20px;font-size:14px;line-height:1.6;color:{MUTED};">
      Click the button below to set your password and activate your account. For your security, this link expires in
      <strong style="color:{TEAL};">{expires_hours} hours</strong>.
    </p>
    <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 24px;">
      <tr>
        <td style="border-radius:12px;background:linear-gradient(135deg,{NAVY} 0%,#0d3260 100%);">
          <a href="{_esc(activation_url)}"
             style="display:inline-block;padding:14px 28px;font-size:14px;font-weight:700;color:#ffffff;text-decoration:none;letter-spacing:0.01em;">
            Activate account &amp; set password
          </a>
        </td>
      </tr>
    </table>
    <p style="margin:0 0 8px;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;color:{MUTED};">
      Or copy this link
    </p>
    <p style="margin:0 0 20px;font-size:12px;line-height:1.5;word-break:break-all;">
      <a href="{_esc(activation_url)}" style="color:{TEAL};text-decoration:underline;">{_esc(activation_url)}</a>
    </p>
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"
      style="background:#f0fdf9;border:1px solid #99f6e4;border-radius:10px;">
      <tr>
        <td style="padding:12px 14px;font-size:12px;line-height:1.5;color:#0f766e;">
          <strong>Tip:</strong> Use a strong password with uppercase letters, numbers, and symbols — the same rules as on the activation page.
        </td>
      </tr>
    </table>
    <p style="margin:20px 0 0;font-size:12px;line-height:1.5;color:{MUTED_LIGHT};">
      If you did not expect this email, you can safely ignore it. No account changes will be made unless you use the link above.
    </p>
    """

    html_body = _layout(
        preheader=f"Activate your DermaCare {role_label} account — link expires in {expires_hours}h",
        hero_title="Activate your account",
        hero_subtitle="Set your password to access the clinical portal",
        body_html=body_html,
    )

    return subject, text_body, html_body
