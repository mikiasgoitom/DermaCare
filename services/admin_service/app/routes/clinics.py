from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from shared.db import get_db
from shared.auth import require_role
import uuid
from datetime import datetime, timezone
from app.tasks import queue_invite_email
from shared.invite_delivery import InviteEmailError
from shared.invitations import invite_expires_at
from pydantic import BaseModel
from typing import Optional

CLINICS_RESPONSE_EXAMPLE = {
    "success": True,
    "data": [
        {
            "id": "7e3a35b9-3b28-4d8b-89a8-73d7f836af5f",
            "clinic_name": "DermaCare Clinic",
            "display_name": "DermaCare",
            "status": "active",
            "region": "Addis Ababa",
            "city": "Addis Ababa",
        }
    ],
    "meta": {"page": 1, "limit": 20, "total": 1},
}

router = APIRouter(
    prefix="/super-admin/clinics",
    tags=["super-admin-clinics"],
    responses={
        200: {"content": {"application/json": {"example": CLINICS_RESPONSE_EXAMPLE}}}
    },
)


class OnboardBody(BaseModel):
    clinic_name: str
    display_name: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    facility_type: Optional[str] = None
    ownership_type: Optional[str] = None
    admin_email: str
    admin_full_name: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "clinic_name": "Demo Clinic",
                "display_name": "Demo Clinic",
                "region": "Addis Ababa",
                "city": "Addis Ababa",
                "facility_type": "Clinic",
                "ownership_type": "Private",
                "admin_email": "admin@hospital.et",
                "admin_full_name": "Hospital Admin",
            }
        }
    }


class ClinicUpdateBody(BaseModel):
    clinic_name: Optional[str] = None
    display_name: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    facility_type: Optional[str] = None
    ownership_type: Optional[str] = None
    status: Optional[str] = None

    model_config = {
        "json_schema_extra": {"example": {"status": "active"}}
    }


@router.get("")
async def list_clinics(
    status: Optional[str] = Query(None),
    plan: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    conditions = []
    params: dict = {"offset": (page - 1) * limit, "limit": limit}

    if status:
        conditions.append("status = :status")
        params["status"] = status
    if plan:
        conditions.append("plan_id = :plan")
        params["plan"] = plan

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    count_r = await db.execute(text(f"SELECT COUNT(*) FROM clinics {where}"), params)
    total = count_r.scalar() or 0

    r = await db.execute(
        text(f"SELECT * FROM clinics {where} ORDER BY created_at DESC OFFSET :offset LIMIT :limit"),
        params,
    )
    rows = r.mappings().all()

    data = [
        {
            "id": str(row["id"]),
            "clinic_name": row["clinic_name"],
            "display_name": row["display_name"],
            "status": row["status"],
            "region": row["region"],
            "city": row["city"],
            "facility_type": row["facility_type"],
            "ownership_type": row["ownership_type"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        for row in rows
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/{id}")
async def get_clinic(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    r = await db.execute(text("SELECT * FROM clinics WHERE id = :id"), {"id": id})
    row = r.mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Clinic not found")

    return {
        "success": True,
        "data": {
            "id": str(row["id"]),
            "clinic_name": row["clinic_name"],
            "display_name": row["display_name"],
            "logo_url": row["logo_url"],
            "facility_type": row["facility_type"],
            "ownership_type": row["ownership_type"],
            "year_established": row["year_established"],
            "business_registration_number": row["business_registration_number"],
            "region": row["region"],
            "city": row["city"],
            "sub_city": row["sub_city"],
            "woreda": row["woreda"],
            "kebele": row["kebele"],
            "license_number": row["license_number"],
            "status": row["status"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
        },
    }


@router.post("/onboard", status_code=201)
async def onboard_clinic(
    body: OnboardBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    now = datetime.now(timezone.utc)
    clinic_id = str(uuid.uuid4())
    user_id = str(uuid.uuid4())
    role_id = str(uuid.uuid4())
    invitation_id = str(uuid.uuid4())
    token = str(uuid.uuid4())

    # Create clinic
    await db.execute(
        text(
            "INSERT INTO clinics (id, clinic_name, display_name, region, city, facility_type, ownership_type, status, created_at, updated_at) "
            "VALUES (:id, :name, :display, :region, :city, :ft, :ot, 'pending', :now, :now)"
        ),
        {
            "id": clinic_id, "name": body.clinic_name, "display": body.display_name,
            "region": body.region, "city": body.city,
            "ft": body.facility_type, "ot": body.ownership_type, "now": now,
        },
    )

    # Check existing user
    existing = await db.execute(
        text("SELECT id FROM users WHERE email = :email"), {"email": body.admin_email}
    )
    existing_user = existing.mappings().first()
    if existing_user:
        user_id = str(existing_user["id"])
    else:
        await db.execute(
            text(
                "INSERT INTO users (id, email, full_name, status, mfa_enabled, created_at, updated_at) "
                "VALUES (:id, :email, :name, 'inactive', false, :now, :now)"
            ),
            {"id": user_id, "email": body.admin_email, "name": body.admin_full_name, "now": now},
        )

    # Find or create clinic_admin role
    role_row = await db.execute(text("SELECT id FROM roles WHERE name = 'clinic_admin'"))
    role_obj = role_row.mappings().first()
    if role_obj:
        actual_role_id = str(role_obj["id"])
    else:
        actual_role_id = str(uuid.uuid4())
        await db.execute(
            text("INSERT INTO roles (id, name, description, created_at) VALUES (:id, 'clinic_admin', 'Clinic Administrator', :now)"),
            {"id": actual_role_id, "now": now},
        )

    # Create user_role
    await db.execute(
        text(
            "INSERT INTO user_roles (id, user_id, role_id, clinic_id) "
            "VALUES (:id, :uid, :rid, :cid)"
        ),
        {"id": str(uuid.uuid4()), "uid": user_id, "rid": actual_role_id, "cid": clinic_id},
    )

    # Clinic membership for the invited clinic administrator
    await db.execute(
        text(
            "INSERT INTO clinic_members (id, clinic_id, user_id, role_id, status, invite_state, joined_at, created_at, updated_at) "
            "VALUES (:id, :cid, :uid, :rid, 'inactive', 'pending', NULL, :now, :now)"
        ),
        {
            "id": str(uuid.uuid4()),
            "cid": clinic_id,
            "uid": user_id,
            "rid": actual_role_id,
            "now": now,
        },
    )

    # Create invitation
    await db.execute(
        text(
            "INSERT INTO invitations (id, email, role, clinic_id, token, expires_at, invited_by, created_at) "
            "VALUES (:id, :email, 'clinic_admin', :cid, :token, :expires, :invited_by, :now)"
        ),
        {
            "id": invitation_id, "email": body.admin_email, "cid": clinic_id,
            "token": token, "expires": invite_expires_at(now),
            "invited_by": current_user.get("user_id"), "now": now,
        },
    )

    await db.commit()

    try:
        queue_invite_email(invitation_id)
    except InviteEmailError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Clinic was created but the invitation email could not be sent.",
                "error": str(exc),
                "invitation_id": invitation_id,
            },
        ) from exc

    return {
        "success": True,
        "data": {
            "clinic_id": clinic_id,
            "user_id": user_id,
            "invitation_token": token,
            "role": "clinic_admin",
            "message": "Clinic onboarded successfully",
        },
    }


@router.patch("/{id}")
async def update_clinic(
    id: str,
    body: ClinicUpdateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    updates = []
    params: dict = {"id": id, "now": datetime.now(timezone.utc)}
    update_data = body.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        updates.append(f"{field} = :{field}")
        params[field] = value

    if not updates:
        return {"success": True, "data": {"message": "No changes"}}

    updates.append("updated_at = :now")
    sql = f"UPDATE clinics SET {', '.join(updates)} WHERE id = :id"
    await db.execute(text(sql), params)
    await db.commit()

    return {"success": True, "data": {"message": "Clinic updated"}}


@router.post("/{id}/activate")
async def activate_clinic(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await db.execute(
        text("UPDATE clinics SET status = 'active', updated_at = :now WHERE id = :id"),
        {"id": id, "now": datetime.now(timezone.utc)},
    )
    await db.commit()
    return {"success": True, "data": {"message": "Clinic activated"}}


@router.post("/{id}/suspend")
async def suspend_clinic(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await db.execute(
        text("UPDATE clinics SET status = 'suspended', updated_at = :now WHERE id = :id"),
        {"id": id, "now": datetime.now(timezone.utc)},
    )
    await db.commit()
    return {"success": True, "data": {"message": "Clinic suspended"}}


@router.get("/{id}/users")
async def list_clinic_users(
    id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    offset = (page - 1) * limit
    count_r = await db.execute(
        text("SELECT COUNT(*) FROM clinic_members WHERE clinic_id = :cid"), {"cid": id}
    )
    total = count_r.scalar() or 0

    r = await db.execute(
        text(
            "SELECT cm.*, u.email, u.full_name FROM clinic_members cm "
            "LEFT JOIN users u ON u.id::text = cm.user_id::text "
            "WHERE cm.clinic_id = :cid ORDER BY cm.created_at DESC OFFSET :offset LIMIT :limit"
        ),
        {"cid": id, "offset": offset, "limit": limit},
    )
    rows = r.mappings().all()

    data = [
        {
            "id": str(row["id"]),
            "user_id": str(row["user_id"]),
            "role": row["role"],
            "status": row["status"],
            "department": row["department"],
            "email": row.get("email"),
            "full_name": row.get("full_name"),
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        for row in rows
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/{id}/analyses")
async def list_clinic_analyses(
    id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    offset = (page - 1) * limit
    count_r = await db.execute(
        text("SELECT COUNT(*) FROM analysis_cases WHERE clinic_id = :cid"), {"cid": id}
    )
    total = count_r.scalar() or 0

    r = await db.execute(
        text(
            "SELECT * FROM analysis_cases WHERE clinic_id = :cid "
            "ORDER BY created_at DESC OFFSET :offset LIMIT :limit"
        ),
        {"cid": id, "offset": offset, "limit": limit},
    )
    rows = r.mappings().all()

    data = [
        {
            "id": str(row["id"]),
            "clinician_id": str(row["clinician_id"]),
            "status": row["status"],
            "predicted_condition": row["predicted_condition"],
            "confidence_score": row["confidence_score"],
            "risk_level": row["risk_level"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        for row in rows
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }
