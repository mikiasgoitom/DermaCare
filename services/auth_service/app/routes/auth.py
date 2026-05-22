from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, text
from shared.db import get_db
from shared.auth import get_current_user
from app.models import (
    User, Session, MFADevice, PasswordResetToken, Invitation,
    UserRole, Role, UserStatus,
)
from app.tasks import send_password_reset_email, send_invite_email
import bcrypt
import jwt
import uuid
import os
import pyotp
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel, model_validator

from shared.role_constants import CLINIC_SCOPED_ROLES, ROLE_SUPER_ADMIN
from shared.invitations import (
    INVITE_EXPIRE_HOURS,
    normalize_invitation_role,
    role_display_name,
)

AUTH_RESPONSE_EXAMPLE = {
    "success": True,
    "data": {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "refresh_token": "b2d1b3b6-30a5-4fb5-8b02-6e8f8a0e0f7a",
        "token_type": "bearer",
        "role": "clinic_admin",
        "clinic_id": "7e3a35b9-3b28-4d8b-89a8-73d7f836af5f",
        "onboarding_state": "complete",
    },
}

router = APIRouter(
    tags=["auth"],
    responses={
        200: {"content": {"application/json": {"example": AUTH_RESPONSE_EXAMPLE}}}
    },
)


# ---------- Request Bodies ----------

class LoginBody(BaseModel):
    email: str
    password: str

    model_config = {
        "json_schema_extra": {
            "example": {"email": "admin@hospital.et", "password": "Admin12345678"}
        }
    }


class LogoutBody(BaseModel):
    refresh_token: str

    model_config = {
        "json_schema_extra": {
            "example": {"refresh_token": "b2d1b3b6-30a5-4fb5-8b02-6e8f8a0e0f7a"}
        }
    }


class RefreshBody(BaseModel):
    refresh_token: str

    model_config = {
        "json_schema_extra": {
            "example": {"refresh_token": "b2d1b3b6-30a5-4fb5-8b02-6e8f8a0e0f7a"}
        }
    }


class SetPasswordBody(BaseModel):
    token: str
    password: str
    password_confirm: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.password_confirm:
            raise ValueError("Passwords do not match")
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "token": "invite-token",
                "password": "ChangeMe123!",
                "password_confirm": "ChangeMe123!",
            }
        }
    }


class MFAVerifyBody(BaseModel):
    code: str

    model_config = {"json_schema_extra": {"example": {"code": "123456"}}}


class ForgotPasswordBody(BaseModel):
    email: str

    model_config = {
        "json_schema_extra": {"example": {"email": "admin@hospital.et"}}
    }


class ResetPasswordBody(BaseModel):
    token: str
    new_password: str

    model_config = {
        "json_schema_extra": {
            "example": {"token": "reset-token", "new_password": "ChangeMe123!"}
        }
    }


class InviteAcceptBody(BaseModel):
    token: str

    model_config = {"json_schema_extra": {"example": {"token": "invite-token"}}}


class ConfirmRoleBody(BaseModel):
    full_name: str | None = None
    phone: str | None = None

    model_config = {
        "json_schema_extra": {
            "example": {"full_name": "Clinician User", "phone": "+251900000000"}
        }
    }
async def _ensure_role_and_user_role(
    db: AsyncSession,
    *,
    user_id: str,
    clinic_id: str | None,
    role_name: str,
    now: datetime,
) -> None:
    if role_name in CLINIC_SCOPED_ROLES and not clinic_id:
        raise HTTPException(
            status_code=400,
            detail=f"Role '{role_name}' requires a clinic_id",
        )
    if role_name == ROLE_SUPER_ADMIN and clinic_id:
        clinic_id = None

    role_row = await db.execute(
        text("SELECT id FROM roles WHERE name = :name"), {"name": role_name}
    )
    role_obj = role_row.mappings().first()
    if role_obj:
        role_id = str(role_obj["id"])
    else:
        role_id = str(uuid.uuid4())
        await db.execute(
            text(
                "INSERT INTO roles (id, name, description, created_at) "
                "VALUES (:id, :name, :description, :now)"
            ),
            {
                "id": role_id,
                "name": role_name,
                "description": f"{role_name} role",
                "now": now,
            },
        )

    if clinic_id is None:
        await db.execute(
            text("DELETE FROM user_roles WHERE user_id = :uid AND clinic_id IS NULL"),
            {"uid": user_id},
        )
    else:
        await db.execute(
            text("DELETE FROM user_roles WHERE user_id = :uid AND clinic_id = :cid"),
            {"uid": user_id, "cid": clinic_id},
        )

    await db.execute(
        text(
            "INSERT INTO user_roles (id, user_id, role_id, clinic_id) "
            "VALUES (:id, :uid, :rid, :cid)"
        ),
        {
            "id": str(uuid.uuid4()),
            "uid": user_id,
            "rid": role_id,
            "cid": clinic_id,
        },
    )


async def _upsert_clinic_member(
    db: AsyncSession,
    *,
    user_id: str,
    clinic_id: str,
    role_name: str,
    now: datetime,
) -> None:
    if role_name in CLINIC_SCOPED_ROLES and not clinic_id:
        raise HTTPException(
            status_code=400,
            detail=f"Role '{role_name}' requires a clinic_id",
        )

    role_row = await db.execute(
        text("SELECT id FROM roles WHERE name = :name"), {"name": role_name}
    )
    role_obj = role_row.mappings().first()
    if role_obj:
        role_id = str(role_obj["id"])
    else:
        role_id = str(uuid.uuid4())
        await db.execute(
            text(
                "INSERT INTO roles (id, name, description, created_at) "
                "VALUES (:id, :name, :description, :now)"
            ),
            {
                "id": role_id,
                "name": role_name,
                "description": f"{role_name} role",
                "now": now,
            },
        )

    member_row = await db.execute(
        text("SELECT id FROM clinic_members WHERE user_id = :uid AND clinic_id = :cid"),
        {"uid": user_id, "cid": clinic_id},
    )
    existing_member = member_row.mappings().first()
    if existing_member:
        await db.execute(
            text(
                "UPDATE clinic_members SET role_id = :role_id, status = 'active', invite_state = 'accepted', "
                "joined_at = COALESCE(joined_at, :now), updated_at = :now WHERE id = :id"
            ),
            {"id": str(existing_member["id"]), "role_id": role_id, "now": now},
        )
    else:
        await db.execute(
            text(
                "INSERT INTO clinic_members (id, clinic_id, user_id, role_id, status, invite_state, joined_at, created_at, updated_at) "
                "VALUES (:id, :clinic_id, :user_id, :role_id, 'active', 'accepted', :now, :now, :now)"
            ),
            {
                "id": str(uuid.uuid4()),
                "clinic_id": clinic_id,
                "user_id": user_id,
                "role_id": role_id,
                "now": now,
            },
        )


# ---------- Routes ----------

@router.post("/auth/login")
async def login(body: LoginBody, request: Request, db: AsyncSession = Depends(get_db)):
    # Find user by email
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Verify password
    if not user.password_hash or not bcrypt.checkpw(
        body.password.encode(), user.password_hash.encode()
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Check user status
    if user.status != UserStatus.active:
        raise HTTPException(status_code=403, detail=f"Account is {user.status.value}")

    # Prefer a clinic-scoped role when the user belongs to a clinic.
    role_result = await db.execute(
        select(UserRole)
        .where(UserRole.user_id == user.id)
        .order_by(UserRole.clinic_id.is_(None))
    )
    user_roles = role_result.scalars().all()
    user_role = user_roles[0] if user_roles else None
    role_name = None
    clinic_id = None
    if user_role:
        role_row = await db.execute(select(Role).where(Role.id == user_role.role_id))
        role_obj = role_row.scalar_one_or_none()
        role_name = role_obj.name if role_obj else None
        clinic_id = str(user_role.clinic_id) if user_role.clinic_id else None

    # Generate tokens
    access_payload = {
        "user_id": str(user.id),
        "email": user.email,
        "role": role_name,
        "clinic_id": clinic_id,
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 15))),
    }
    access_token = jwt.encode(
        access_payload,
        os.getenv("JWT_SECRET"),
        algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
    )
    refresh_token = str(uuid.uuid4())

    # Create session
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))
    )
    session = Session(
        user_id=user.id,
        refresh_token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=expires_at,
        revoked=False,
    )
    db.add(session)

    # Update last login
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()

    # Determine onboarding state
    onboarding_state = "complete"
    if not user.accepted_terms_at:
        onboarding_state = "accept_terms"
    elif not user.full_name:
        onboarding_state = "confirm_role"

    return {
        "success": True,
        "data": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "role": role_name,
            "clinic_id": clinic_id,
            "onboarding_state": onboarding_state,
        },
    }


@router.post("/auth/logout")
async def logout(
    body: LogoutBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(
        select(Session).where(Session.refresh_token == body.refresh_token)
    )
    session = result.scalar_one_or_none()
    if session:
        session.revoked = True
        await db.commit()
    return {"success": True, "data": {"message": "Logged out successfully"}}


@router.post("/auth/refresh")
async def refresh(body: RefreshBody, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Session).where(Session.refresh_token == body.refresh_token)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    if session.revoked:
        raise HTTPException(status_code=401, detail="Token has been revoked")
    if session.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Refresh token expired")

    # Get user
    user_result = await db.execute(select(User).where(User.id == session.user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    # Get role (prefer clinic-scoped assignment)
    role_result = await db.execute(
        select(UserRole)
        .where(UserRole.user_id == user.id)
        .order_by(UserRole.clinic_id.is_(None))
    )
    user_roles = role_result.scalars().all()
    user_role = user_roles[0] if user_roles else None
    role_name = None
    clinic_id = None
    if user_role:
        role_row = await db.execute(select(Role).where(Role.id == user_role.role_id))
        role_obj = role_row.scalar_one_or_none()
        role_name = role_obj.name if role_obj else None
        clinic_id = str(user_role.clinic_id) if user_role.clinic_id else None

    # Generate new tokens
    access_payload = {
        "user_id": str(user.id),
        "email": user.email,
        "role": role_name,
        "clinic_id": clinic_id,
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 15))),
    }
    new_access_token = jwt.encode(
        access_payload,
        os.getenv("JWT_SECRET"),
        algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
    )
    new_refresh_token = str(uuid.uuid4())

    # Rotate session
    session.refresh_token = new_refresh_token
    session.expires_at = datetime.now(timezone.utc) + timedelta(
        days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7))
    )
    await db.commit()

    return {
        "success": True,
        "data": {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        },
    }


@router.get("/auth/me")
async def me(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get roles
    roles_result = await db.execute(
        select(UserRole).where(UserRole.user_id == user.id)
    )
    user_roles = roles_result.scalars().all()
    roles_data = []
    for ur in user_roles:
        role_row = await db.execute(select(Role).where(Role.id == ur.role_id))
        role_obj = role_row.scalar_one_or_none()
        roles_data.append({
            "role": role_obj.name if role_obj else None,
            "clinic_id": str(ur.clinic_id) if ur.clinic_id else None,
        })

    # Get clinic membership info
    clinic_membership = None
    clinic_member_result = await db.execute(
        text(
            "SELECT cm.clinic_id, cm.status, cm.department, r.name AS role_name "
            "FROM clinic_members cm "
            "LEFT JOIN roles r ON r.id = cm.role_id "
            "WHERE cm.user_id = :uid LIMIT 1"
        ),
        {"uid": str(user.id)},
    )
    cm_row = clinic_member_result.mappings().first()
    if cm_row:
        clinic_membership = {
            "clinic_id": str(cm_row["clinic_id"]),
            "role": cm_row["role_name"],
            "status": cm_row["status"],
            "department": cm_row["department"],
        }

    return {
        "success": True,
        "data": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "phone": user.phone,
            "status": user.status.value,
            "mfa_enabled": user.mfa_enabled,
            "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
            "accepted_terms_at": user.accepted_terms_at.isoformat() if user.accepted_terms_at else None,
            "roles": roles_data,
            "clinic_membership": clinic_membership,
            "created_at": user.created_at.isoformat(),
        },
    }


@router.get("/auth/invitations/validate")
async def validate_invitation(
    token: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Invitation).where(Invitation.token == token))
    invitation = result.scalar_one_or_none()
    if not invitation:
        raise HTTPException(status_code=404, detail="Invalid invitation token")

    now = datetime.now(timezone.utc)
    expired = invitation.expires_at < now
    accepted = invitation.accepted_at is not None

    clinic_name = None
    invited_by_name = None
    if invitation.clinic_id:
        clinic_row = await db.execute(
            text(
                "SELECT clinic_name, display_name FROM clinics WHERE id = :id"
            ),
            {"id": str(invitation.clinic_id)},
        )
        clinic = clinic_row.mappings().first()
        if clinic:
            clinic_name = clinic["display_name"] or clinic["clinic_name"]

    if invitation.invited_by:
        inviter_row = await db.execute(
            text("SELECT full_name FROM users WHERE id = :id"),
            {"id": str(invitation.invited_by)},
        )
        inviter = inviter_row.mappings().first()
        if inviter:
            invited_by_name = inviter["full_name"]

    valid = not expired and not accepted
    return {
        "success": True,
        "data": {
            "valid": valid,
            "email": invitation.email,
            "role": normalize_invitation_role(invitation.role),
            "role_label": role_display_name(invitation.role),
            "clinic_name": clinic_name,
            "invited_by_name": invited_by_name,
            "expires_at": invitation.expires_at.isoformat(),
            "accepted": accepted,
            "expired": expired,
            "expires_in_hours": INVITE_EXPIRE_HOURS,
        },
    }


@router.post("/auth/set-password")
async def set_password(body: SetPasswordBody, db: AsyncSession = Depends(get_db)):
    if body.password != body.password_confirm:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    # Validate invitation token
    result = await db.execute(
        select(Invitation).where(Invitation.token == body.token)
    )
    invitation = result.scalar_one_or_none()
    if not invitation:
        raise HTTPException(status_code=400, detail="Invalid invitation token")
    if invitation.accepted_at:
        raise HTTPException(status_code=400, detail="Invitation already accepted")
    if invitation.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invitation expired")

    # Find or create user
    user_result = await db.execute(
        select(User).where(User.email == invitation.email)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Hash and store password
    hashed = bcrypt.hashpw(body.password.encode(), bcrypt.gensalt()).decode()
    user.password_hash = hashed
    user.status = UserStatus.active

    now = datetime.now(timezone.utc)
    await _ensure_role_and_user_role(
        db,
        user_id=str(user.id),
        clinic_id=str(invitation.clinic_id) if invitation.clinic_id else None,
        role_name=invitation.role,
        now=now,
    )
    if invitation.clinic_id:
        await _upsert_clinic_member(
            db,
            user_id=str(user.id),
            clinic_id=str(invitation.clinic_id),
            role_name=invitation.role,
            now=now,
        )

    # Mark invitation accepted
    invitation.accepted_at = now
    await db.commit()

    return {"success": True, "data": {"message": "Password set successfully"}}


@router.post("/auth/mfa/setup")
async def mfa_setup(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")
    secret = pyotp.random_base32()

    device = MFADevice(
        user_id=user_id,
        totp_secret=secret,
        is_verified=False,
    )
    db.add(device)
    await db.commit()

    otpauth_url = pyotp.totp.TOTP(secret).provisioning_uri(
        name=current_user.get("email", ""),
        issuer_name="DermaCare",
    )

    return {
        "success": True,
        "data": {"secret": secret, "otpauth_url": otpauth_url},
    }


@router.post("/auth/mfa/verify")
async def mfa_verify(
    body: MFAVerifyBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")

    # Get unverified MFA device
    result = await db.execute(
        select(MFADevice).where(
            MFADevice.user_id == user_id, MFADevice.is_verified == False
        )
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="No MFA device pending verification")

    # Verify TOTP code
    totp = pyotp.TOTP(device.totp_secret)
    if not totp.verify(body.code):
        raise HTTPException(status_code=400, detail="Invalid TOTP code")

    # Mark verified
    device.is_verified = True

    # Update user
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if user:
        user.mfa_enabled = True

    await db.commit()
    return {"success": True, "data": {"message": "MFA verified and enabled"}}


@router.post("/auth/password/forgot")
async def forgot_password(body: ForgotPasswordBody, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user:
        # Return success even if user not found (security best practice)
        return {"success": True, "data": {"message": "Reset email sent"}}

    token = str(uuid.uuid4())
    reset_token = PasswordResetToken(
        user_id=user.id,
        token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        used=False,
    )
    db.add(reset_token)
    await db.commit()

    send_password_reset_email.delay(str(user.id), token)

    return {"success": True, "data": {"message": "Reset email sent"}}


@router.post("/auth/password/reset")
async def reset_password(body: ResetPasswordBody, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PasswordResetToken).where(PasswordResetToken.token == body.token)
    )
    reset_token = result.scalar_one_or_none()
    if not reset_token:
        raise HTTPException(status_code=400, detail="Invalid reset token")
    if reset_token.used:
        raise HTTPException(status_code=400, detail="Token already used")
    if reset_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Token expired")

    # Update user password
    user_result = await db.execute(
        select(User).where(User.id == reset_token.user_id)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    hashed = bcrypt.hashpw(body.new_password.encode(), bcrypt.gensalt()).decode()
    user.password_hash = hashed
    reset_token.used = True
    await db.commit()

    return {"success": True, "data": {"message": "Password reset successfully"}}


@router.post("/auth/invites/accept")
async def accept_invite(body: InviteAcceptBody, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Invitation).where(Invitation.token == body.token)
    )
    invitation = result.scalar_one_or_none()
    if not invitation:
        raise HTTPException(status_code=400, detail="Invalid invitation token")
    if invitation.accepted_at:
        raise HTTPException(status_code=400, detail="Invitation already accepted")
    if invitation.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invitation expired")

    # Find user
    user_result = await db.execute(
        select(User).where(User.email == invitation.email)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    now = datetime.now(timezone.utc)
    await _ensure_role_and_user_role(
        db,
        user_id=str(user.id),
        clinic_id=str(invitation.clinic_id) if invitation.clinic_id else None,
        role_name=invitation.role,
        now=now,
    )

    # Insert clinic_members row if clinic_id is present
    if invitation.clinic_id:
        await _upsert_clinic_member(
            db,
            user_id=str(user.id),
            clinic_id=str(invitation.clinic_id),
            role_name=invitation.role,
            now=now,
        )

    invitation.accepted_at = now
    await db.commit()

    return {"success": True, "data": {"message": "Invitation accepted"}}


@router.post("/auth/onboarding/accept-terms")
async def accept_terms(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.accepted_terms_at = datetime.now(timezone.utc)
    await db.commit()

    return {"success": True, "data": {"message": "Terms accepted"}}


@router.post("/auth/onboarding/confirm-role")
async def confirm_role(
    body: ConfirmRoleBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if body.full_name is not None:
        user.full_name = body.full_name
    if body.phone is not None:
        user.phone = body.phone
    await db.commit()

    return {"success": True, "data": {"message": "Role confirmed"}}
