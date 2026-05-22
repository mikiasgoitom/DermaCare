# Mailtrap email setup

DermaCare sends invitation emails through SMTP. [Mailtrap](https://mailtrap.io) is recommended for development (Email Testing inbox) and production (Email Sending).

## 1. Mailtrap Email Testing (development)

1. Create a free Mailtrap account and open **Email Testing**.
2. Select your inbox → **SMTP Settings**.
3. Copy **Host**, **Port**, **Username**, and **Password** into your `.env`:

```env
FRONTEND_URL=http://localhost:3000

SMTP_HOST=sandbox.smtp.mailtrap.io
SMTP_PORT=2525
SMTP_USER=<from Mailtrap>
SMTP_PASSWORD=<from Mailtrap>
SMTP_FROM=noreply@dermacare.app
SMTP_FROM_NAME=DermaCare
SMTP_USE_TLS=true
SMTP_USE_SSL=false
```

4. Restart API services: `docker compose up -d --build auth-service clinic-service admin-service`

5. Trigger an invite (super admin clinic onboard or clinic admin → invite clinician). The message appears in your Mailtrap inbox with the themed HTML template.

## 2. Activation link

Emails include a button linking to:

`{FRONTEND_URL}/auth/activate?token=<uuid>`

Ensure `FRONTEND_URL` matches where users open the app (e.g. `http://localhost:3000` locally).

## 3. Without SMTP

If `SMTP_HOST` is empty, emails are logged to the service console as `[EMAIL:dev]` with the plain-text body and activation URL.

## 4. Production (Mailtrap Email Sending)

Use **Email Sending** credentials in Mailtrap and set:

```env
SMTP_HOST=live.smtp.mailtrap.io
SMTP_PORT=587
# ... same USER/PASSWORD from Sending domain
```

## Troubleshooting

| Issue | Fix |
| ----- | --- |
| No email in Mailtrap | Confirm `.env` is loaded (`docker compose` `env_file: .env`) and SMTP vars are set |
| Connection refused | Try port `2525` with `SMTP_USE_TLS=true`, or `465` with `SMTP_USE_SSL=true` |
| Link goes to wrong host | Set `FRONTEND_URL` to your public frontend URL |
