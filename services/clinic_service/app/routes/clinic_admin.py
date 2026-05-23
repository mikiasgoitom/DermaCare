from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from shared.db import get_db
from shared.auth import require_role
from shared.utils import paginate, file_save
from app.models import (
    Clinic, ClinicMember, ClinicSettings, AccessRequest,
    MemberRole, MemberStatus, InviteState, AccessRequestStatus,
)
from app.tasks import queue_invite_email
from shared.invite_delivery import InviteEmailError
from shared.invitations import invite_expires_at, normalize_invitation_role
import uuid
import os
from datetime import datetime, timezone
from pydantic import BaseModel
from typing import Optional

CLINIC_ADMIN_RESPONSE_EXAMPLE = {
    "success": True,
    "data": {
        "id": "7e3a35b9-3b28-4d8b-89a8-73d7f836af5f",
        "clinic_name": "DermaCare Clinic",
        "city": "Addis Ababa",
        "status": "active",
    },
}

router = APIRouter(
    prefix="/admin/clinic",
    tags=["clinic-admin"],
    responses={
        200: {
            "content": {"application/json": {"example": CLINIC_ADMIN_RESPONSE_EXAMPLE}}
        }
    },
)


def _get_clinic_id(current_user: dict) -> str:
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        raise HTTPException(status_code=400, detail="No clinic associated with user")
    return clinic_id


# ---------- Request Bodies ----------

class ClinicProfileUpdate(BaseModel):
    clinic_name: Optional[str] = None
    display_name: Optional[str] = None
    logo_url: Optional[str] = None
    facility_type: Optional[str] = None
    ownership_type: Optional[str] = None
    year_established: Optional[int] = None
    business_registration_number: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    sub_city: Optional[str] = None
    woreda: Optional[str] = None
    kebele: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "clinic_name": "DermaCare Clinic",
                "city": "Addis Ababa",
                "region": "Addis Ababa",
                "facility_type": "Clinic",
            }
        }
    }


class MemberCreateBody(BaseModel):
    email: str
    full_name: str
    role: str
    department: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "clinician@example.com",
                "full_name": "Clinician User",
                "role": "clinician",
                "department": "Dermatology",
            }
        }
    }


async def _ensure_role_id(db: AsyncSession, role_name: str, now: datetime) -> str:
    role_row = await db.execute(
        text("SELECT id FROM roles WHERE name = :name"), {"name": role_name}
    )
    role_obj = role_row.mappings().first()
    if role_obj:
        return str(role_obj["id"])

    role_id = str(uuid.uuid4())
    await db.execute(
        text(
            "INSERT INTO roles (id, name, description, created_at) "
            "VALUES (:id, :name, :description, :now)"
        ),
        {
            "id": role_id,
            "name": role_name,
            "description": role_name.replace("_", " ").title(),
            "now": now,
        },
    )
    return role_id


async def _lookup_role_name(db: AsyncSession, role_id: str) -> Optional[str]:
    role_row = await db.execute(text("SELECT name FROM roles WHERE id = :id"), {"id": role_id})
    role_obj = role_row.mappings().first()
    return role_obj["name"] if role_obj else None


async def _ensure_member_membership(
    db: AsyncSession,
    *,
    user_id: str,
    clinic_id: str,
    role_name: str,
    department: Optional[str],
    now: datetime,
) -> None:
    if not clinic_id:
        raise HTTPException(
            status_code=400,
            detail="Clinic membership requires a clinic_id",
        )

    role_id = await _ensure_role_id(db, role_name, now)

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

    member_row = await db.execute(
        text("SELECT id FROM clinic_members WHERE user_id = :uid AND clinic_id = :cid"),
        {"uid": user_id, "cid": clinic_id},
    )
    existing_member = member_row.mappings().first()
    if existing_member:
        await db.execute(
            text(
                "UPDATE clinic_members SET role_id = :role_id, status = 'inactive', "
                "invite_state = 'pending', department = :department, updated_at = :now "
                "WHERE id = :id"
            ),
            {
                "id": str(existing_member["id"]),
                "role_id": role_id,
                "department": department,
                "now": now,
            },
        )
    else:
        await db.execute(
            text(
                "INSERT INTO clinic_members (id, clinic_id, user_id, role_id, department, status, invite_state, joined_at, created_at, updated_at) "
                "VALUES (:id, :clinic_id, :user_id, :role_id, :department, 'inactive', 'pending', NULL, :now, :now)"
            ),
            {
                "id": str(uuid.uuid4()),
                "clinic_id": clinic_id,
                "user_id": user_id,
                "role_id": role_id,
                "department": department,
                "now": now,
            },
        )


class MemberUpdateBody(BaseModel):
    role: Optional[str] = None
    department: Optional[str] = None
    status: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {"role": "clinician", "status": "active"}
        }
    }


class RejectBody(BaseModel):
    review_note: Optional[str] = None

    model_config = {
        "json_schema_extra": {"example": {"review_note": "Missing document"}}
    }


class SettingsUpdateBody(BaseModel):
    model_confidence_threshold: Optional[float] = None
    notification_preferences: Optional[dict] = None
    branding: Optional[dict] = None
    language: Optional[str] = None
    timezone: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "model_confidence_threshold": 0.75,
                "language": "en",
                "timezone": "Africa/Addis_Ababa",
            }
        }
    }


# ---------- Clinic Profile ----------

@router.get("/profile")
async def get_clinic_profile(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(select(Clinic).where(Clinic.id == clinic_id))
    clinic = result.scalar_one_or_none()
    if not clinic:
        raise HTTPException(status_code=404, detail="Clinic not found")

    return {
        "success": True,
        "data": {
            "id": str(clinic.id),
            "clinic_name": clinic.clinic_name,
            "display_name": clinic.display_name,
            "logo_url": clinic.logo_url,
            "facility_type": clinic.facility_type.value if clinic.facility_type is not None else None,
            "ownership_type": clinic.ownership_type.value if clinic.ownership_type is not None else None,
            "year_established": clinic.year_established,
            "business_registration_number": clinic.business_registration_number,
            "region": clinic.region,
            "city": clinic.city,
            "sub_city": clinic.sub_city,
            "woreda": clinic.woreda,
            "kebele": clinic.kebele,
            "license_number": clinic.license_number,
            "license_issue_date": clinic.license_issue_date.isoformat() if clinic.license_issue_date is not None else None,
            "license_expiry_date": clinic.license_expiry_date.isoformat() if clinic.license_expiry_date is not None else None,
            "license_document_path": clinic.license_document_path,
            "status": clinic.status.value,
            "created_at": clinic.created_at.isoformat(),
            "updated_at": clinic.updated_at.isoformat(),
        },
    }


@router.patch("/profile")
async def update_clinic_profile(
    body: ClinicProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(select(Clinic).where(Clinic.id == clinic_id))
    clinic = result.scalar_one_or_none()
    if not clinic:
        raise HTTPException(status_code=404, detail="Clinic not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(clinic, field, value)

    await db.commit()
    await db.refresh(clinic)

    return {"success": True, "data": {"message": "Clinic profile updated", "id": str(clinic.id)}}


# ---------- License ----------

@router.post("/license")
async def upload_license(
    license_number: str = Form(...),
    license_issue_date: str = Form(...),
    license_expiry_date: str = Form(...),
    license_document: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(select(Clinic).where(Clinic.id == clinic_id))
    clinic = result.scalar_one_or_none()
    if not clinic:
        raise HTTPException(status_code=404, detail="Clinic not found")

    storage_dir = os.getenv(
        "LICENSE_DOCUMENT_STORAGE_PATH", "/app/app/storage/license_documents"
    )
    save_dir = os.path.join(storage_dir, str(clinic_id))
    saved_path = await file_save(license_document, save_dir)

    clinic.license_number = license_number
    clinic.license_issue_date = datetime.fromisoformat(license_issue_date)
    clinic.license_expiry_date = datetime.fromisoformat(license_expiry_date)
    clinic.license_document_path = saved_path
    await db.commit()

    return {"success": True, "data": {"message": "License uploaded", "path": saved_path}}


# ---------- Members ----------

@router.get("/members")
async def list_members(
    role: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    params: dict = {
        "clinic_id": str(clinic_id),
        "offset": (page - 1) * limit,
        "limit": limit,
    }

    filters = ["cm.clinic_id::text = :clinic_id"]

    if role:
        role_name = role.strip().lower()
        role_row = await db.execute(text("SELECT id FROM roles WHERE name = :name"), {"name": role_name})
        role_obj = role_row.mappings().first()
        if not role_obj:
            return {
                "success": True,
                "data": [],
                "meta": {"page": page, "limit": limit, "total": 0},
            }
        filters.append("cm.role_id::text = :role_id")
        params["role_id"] = str(role_obj["id"])
    if status:
        filters.append("cm.status::text = :status")
        params["status"] = status.strip().lower()

    search_clause = ""
    if search:
        filters.append("(u.email ILIKE :search OR u.full_name ILIKE :search)")
        params["search"] = f"%{search.strip()}%"

    where_clause = " AND ".join(filters)

    total_result = await db.execute(
        text(
            "SELECT COUNT(*) FROM clinic_members cm "
            "LEFT JOIN users u ON u.id::text = cm.user_id::text "
            f"WHERE {where_clause}"
        ),
        params,
    )
    total = total_result.scalar() or 0

    result = await db.execute(
        text(
            "SELECT cm.id, cm.clinic_id, cm.user_id, cm.role_id, cm.department, cm.status, cm.invite_state, "
            "cm.joined_at, cm.created_at, u.email, u.full_name, u.phone, r.name AS role_name "
            "FROM clinic_members cm "
            "LEFT JOIN users u ON u.id::text = cm.user_id::text "
            "LEFT JOIN roles r ON r.id::text = cm.role_id::text "
            f"WHERE {where_clause} "
            "ORDER BY cm.created_at DESC OFFSET :offset LIMIT :limit"
        ),
        params,
    )
    rows = result.mappings().all()

    data = []
    for row in rows:
        data.append(
            {
                "id": str(row["id"]),
                "clinic_id": str(row["clinic_id"]),
                "user_id": str(row["user_id"]),
                "role": row["role_name"],
                "department": row["department"],
                "status": row["status"],
                "invite_state": row["invite_state"],
                "joined_at": row["joined_at"].isoformat() if row["joined_at"] else None,
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "email": row["email"],
                "full_name": row["full_name"],
                "phone": row["phone"],
            }
        )

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.post("/members")
async def create_member(
    body: MemberCreateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    now = datetime.now(timezone.utc)
    new_user_id = str(uuid.uuid4())

    # Check if user already exists
    existing = await db.execute(
        text("SELECT id FROM users WHERE email = :email"), {"email": body.email}
    )
    existing_user = existing.mappings().first()
    if existing_user:
        new_user_id = str(existing_user["id"])
    else:
        # Create user record
        await db.execute(
            text(
                "INSERT INTO users (id, email, full_name, status, mfa_enabled, created_at, updated_at) "
                "VALUES (:id, :email, :full_name, 'inactive', false, :now, :now)"
            ),
            {"id": new_user_id, "email": body.email, "full_name": body.full_name, "now": now},
        )

    invite_role = (body.role or "clinician").strip().lower()
    if invite_role not in {"clinician", "clinic_admin"}:
        invite_role = "clinician"

    await _ensure_member_membership(
        db,
        user_id=new_user_id,
        clinic_id=clinic_id,
        role_name=invite_role,
        department=body.department,
        now=now,
    )

    # Create invitation
    invitation_id = str(uuid.uuid4())
    token = str(uuid.uuid4())
    await db.execute(
        text(
            "INSERT INTO invitations (id, email, role, clinic_id, token, expires_at, invited_by, created_at) "
            "VALUES (:id, :email, :role, :clinic_id, :token, :expires_at, :invited_by, :now)"
        ),
        {
            "id": invitation_id,
            "email": body.email,
            "role": invite_role,
            "clinic_id": clinic_id,
            "token": token,
            "expires_at": invite_expires_at(now),
            "invited_by": current_user.get("user_id"),
            "now": now,
        },
    )

    await db.commit()

    try:
        queue_invite_email(invitation_id, str(clinic_id))
    except InviteEmailError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Clinician was created but the invitation email could not be sent.",
                "error": str(exc),
                "invitation_id": invitation_id,
                "hint": "Check SMTP settings and clinic-service logs, then use resend-invite.",
            },
        ) from exc

    return {
        "success": True,
        "data": {
            "role": invite_role,
            "user_id": new_user_id,
            "invitation_token": token,
            "email_sent": True,
            "message": "Member created and invitation email sent",
        },
    }


@router.get("/members/{id}")
async def get_member(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicMember).where(ClinicMember.id == id, ClinicMember.clinic_id == clinic_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    user_row = await db.execute(
        text("SELECT email, full_name, phone FROM users WHERE id = :uid"),
        {"uid": str(member.user_id)},
    )
    user_info = user_row.mappings().first()

    data = {
        "id": str(member.id),
        "clinic_id": str(member.clinic_id),
        "user_id": str(member.user_id),
        "role": await _lookup_role_name(db, str(member.role_id)),
        "department": member.department,
        "status": member.status.value if member.status else None,
        "invite_state": member.invite_state.value if member.invite_state else None,
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "created_at": member.created_at.isoformat(),
    }
    if user_info:
        data["email"] = user_info["email"]
        data["full_name"] = user_info["full_name"]
        data["phone"] = user_info["phone"]

    return {"success": True, "data": data}


@router.patch("/members/{id}")
async def update_member(
    id: str,
    body: MemberUpdateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicMember).where(ClinicMember.id == id, ClinicMember.clinic_id == clinic_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if body.role is not None:
        role_id = await _ensure_role_id(db, body.role, datetime.now(timezone.utc))
        member.role_id = uuid.UUID(role_id)

        user_role_row = await db.execute(
            text("SELECT id FROM user_roles WHERE user_id = :uid AND clinic_id = :cid"),
            {"uid": str(member.user_id), "cid": str(clinic_id)},
        )
        user_role_obj = user_role_row.mappings().first()
        if user_role_obj:
            await db.execute(
                text("UPDATE user_roles SET role_id = :rid WHERE id = :id"),
                {"rid": role_id, "id": str(user_role_obj["id"])},
            )
        else:
            await db.execute(
                text(
                    "INSERT INTO user_roles (id, user_id, role_id, clinic_id) "
                    "VALUES (:id, :uid, :rid, :cid)"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "uid": str(member.user_id),
                    "rid": role_id,
                    "cid": str(clinic_id),
                },
            )
    if body.department is not None:
        member.department = body.department
    if body.status is not None:
        member.status = MemberStatus(body.status)
    await db.commit()

    return {"success": True, "data": {"message": "Member updated"}}


@router.post("/members/{id}/suspend")
async def suspend_member(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicMember).where(ClinicMember.id == id, ClinicMember.clinic_id == clinic_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member.status = MemberStatus.suspended
    await db.commit()

    return {"success": True, "data": {"message": "Member suspended"}}


@router.post("/members/{id}/reactivate")
async def reactivate_member(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicMember).where(ClinicMember.id == id, ClinicMember.clinic_id == clinic_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member.status = MemberStatus.active
    await db.commit()

    return {"success": True, "data": {"message": "Member reactivated"}}


@router.post("/members/{id}/resend-invite")
async def resend_invite(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicMember).where(ClinicMember.id == id, ClinicMember.clinic_id == clinic_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Get user email
    user_row = await db.execute(
        text("SELECT email FROM users WHERE id = :uid"), {"uid": str(member.user_id)}
    )
    user_info = user_row.mappings().first()
    if not user_info:
        raise HTTPException(status_code=404, detail="User not found")

    # Create new invitation
    now = datetime.now(timezone.utc)
    invitation_id = str(uuid.uuid4())
    token = str(uuid.uuid4())
    role_name = await _lookup_role_name(db, str(member.role_id)) or "clinician"
    await db.execute(
        text(
            "INSERT INTO invitations (id, email, role, clinic_id, token, expires_at, invited_by, created_at) "
            "VALUES (:id, :email, :role, :clinic_id, :token, :expires_at, :invited_by, :now)"
        ),
        {
            "id": invitation_id,
            "email": user_info["email"],
            "role": role_name,
            "clinic_id": str(clinic_id),
            "token": token,
            "expires_at": invite_expires_at(now),
            "invited_by": current_user.get("user_id"),
            "now": now,
        },
    )
    await db.commit()

    try:
        queue_invite_email(invitation_id, str(clinic_id))
    except InviteEmailError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Invitation was created but the email could not be sent.",
                "error": str(exc),
            },
        ) from exc

    return {"success": True, "data": {"message": "Invitation resent", "email_sent": True}}


# ---------- Access Requests ----------

@router.get("/access-requests")
async def list_access_requests(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    query = select(AccessRequest).where(
        AccessRequest.clinic_id == clinic_id,
        AccessRequest.status == AccessRequestStatus.pending,
    )
    count_q = select(func.count()).select_from(AccessRequest).where(
        AccessRequest.clinic_id == clinic_id,
        AccessRequest.status == AccessRequestStatus.pending,
    )

    total_result = await db.execute(count_q)
    total = total_result.scalar()

    query = query.order_by(AccessRequest.created_at.desc())
    query = paginate(query, page, limit)
    result = await db.execute(query)
    requests = result.scalars().all()

    data = [
        {
            "id": str(r.id),
            "user_id": str(r.user_id),
            "clinic_id": str(r.clinic_id),
            "license_number": r.license_number,
            "institution": r.institution,
            "role_requested": r.role_requested,
            "department": r.department,
            "document_path": r.document_path,
            "status": r.status.value,
            "created_at": r.created_at.isoformat(),
        }
        for r in requests
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.post("/access-requests/{id}/approve")
async def approve_access_request(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(AccessRequest).where(
            AccessRequest.id == id, AccessRequest.clinic_id == clinic_id
        )
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Access request not found")

    now = datetime.now(timezone.utc)
    req.status = AccessRequestStatus.approved
    req.reviewed_by = current_user.get("user_id")
    req.reviewed_at = now

    # Get user email
    user_row = await db.execute(
        text("SELECT email FROM users WHERE id = :uid"), {"uid": str(req.user_id)}
    )
    user_info = user_row.mappings().first()
    email = user_info["email"] if user_info else "unknown@unknown.com"

    # Create invitation
    invitation_id = str(uuid.uuid4())
    token = str(uuid.uuid4())
    await db.execute(
        text(
            "INSERT INTO invitations (id, email, role, clinic_id, token, expires_at, invited_by, created_at) "
            "VALUES (:id, :email, :role, :clinic_id, :token, :expires_at, :invited_by, :now)"
        ),
        {
            "id": invitation_id,
            "email": email,
            "role": normalize_invitation_role(req.role_requested),
            "clinic_id": str(clinic_id),
            "token": token,
            "expires_at": invite_expires_at(now),
            "invited_by": current_user.get("user_id"),
            "now": now,
        },
    )
    await db.commit()

    try:
        queue_invite_email(invitation_id, str(clinic_id))
    except InviteEmailError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Request approved but invitation email could not be sent.",
                "error": str(exc),
            },
        ) from exc

    return {"success": True, "data": {"message": "Access request approved", "email_sent": True}}


@router.post("/access-requests/{id}/reject")
async def reject_access_request(
    id: str,
    body: RejectBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(AccessRequest).where(
            AccessRequest.id == id, AccessRequest.clinic_id == clinic_id
        )
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Access request not found")

    req.status = AccessRequestStatus.rejected
    req.review_note = body.review_note
    req.reviewed_by = current_user.get("user_id")
    req.reviewed_at = datetime.now(timezone.utc)
    await db.commit()

    return {"success": True, "data": {"message": "Access request rejected"}}


# ---------- Settings ----------

@router.get("/settings")
async def get_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicSettings).where(ClinicSettings.clinic_id == clinic_id)
    )
    settings = result.scalar_one_or_none()
    if not settings:
        settings = ClinicSettings(clinic_id=clinic_id)
        db.add(settings)
        await db.commit()
        await db.refresh(settings)

    return {
        "success": True,
        "data": {
            "id": str(settings.id),
            "clinic_id": str(settings.clinic_id),
            "model_confidence_threshold": settings.model_confidence_threshold,
            "notification_preferences": settings.notification_preferences,
            "branding": settings.branding,
            "language": settings.language,
            "timezone": settings.timezone,
            "updated_at": settings.updated_at.isoformat(),
        },
    }


@router.patch("/settings")
async def update_settings(
    body: SettingsUpdateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = _get_clinic_id(current_user)
    result = await db.execute(
        select(ClinicSettings).where(ClinicSettings.clinic_id == clinic_id)
    )
    settings = result.scalar_one_or_none()
    if not settings:
        settings = ClinicSettings(clinic_id=clinic_id)
        db.add(settings)

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(settings, field, value)

    await db.commit()
    return {"success": True, "data": {"message": "Settings updated"}}
