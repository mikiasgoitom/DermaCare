from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from shared.db import get_db
from shared.auth import require_role
import uuid
from datetime import datetime, timezone
from app.tasks import queue_invite_email
from shared.invitations import invite_expires_at
from pydantic import BaseModel
from typing import Optional

ADMINS_RESPONSE_EXAMPLE = {
    "success": True,
    "data": [
        {
            "id": "2d27d1f6-8bf4-4b3f-a0e6-9c9b2a2f1f2c",
            "email": "superadmin@dermadx.com",
            "full_name": "Super Admin",
            "phone": "+251900000000",
            "status": "active",
        }
    ],
    "meta": {"page": 1, "limit": 20, "total": 1},
}

router = APIRouter(
    prefix="/super-admin/admins",
    tags=["super-admin-admins"],
    responses={
        200: {"content": {"application/json": {"example": ADMINS_RESPONSE_EXAMPLE}}}
    },
)


class AdminCreateBody(BaseModel):
    email: str
    full_name: str
    phone: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "newadmin@hospital.et",
                "full_name": "New Admin",
                "phone": "+251900000000",
            }
        }
    }


class AdminUpdateBody(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None

    model_config = {
        "json_schema_extra": {"example": {"phone": "+251911111111"}}
    }


@router.get("")
async def list_admins(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    offset = (page - 1) * limit

    count_r = await db.execute(
        text(
            "SELECT COUNT(*) FROM users u "
            "INNER JOIN user_roles ur ON ur.user_id = u.id "
            "INNER JOIN roles r ON r.id = ur.role_id "
            "WHERE r.name = 'super_admin'"
        )
    )
    total = count_r.scalar() or 0

    r = await db.execute(
        text(
            "SELECT u.id, u.email, u.full_name, u.phone, u.status, u.last_login_at, u.created_at "
            "FROM users u "
            "INNER JOIN user_roles ur ON ur.user_id = u.id "
            "INNER JOIN roles r ON r.id = ur.role_id "
            "WHERE r.name = 'super_admin' "
            "ORDER BY u.created_at DESC OFFSET :offset LIMIT :limit"
        ),
        {"offset": offset, "limit": limit},
    )
    rows = r.mappings().all()

    data = [
        {
            "id": str(row["id"]),
            "email": row["email"],
            "full_name": row["full_name"],
            "phone": row["phone"],
            "status": row["status"],
            "last_login_at": row["last_login_at"].isoformat() if row["last_login_at"] else None,
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        for row in rows
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/clinic-admins")
async def list_clinic_admins(
    clinic_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    offset = (page - 1) * limit
    params: dict = {"offset": offset, "limit": limit}
    clinic_filter = ""

    if clinic_id:
        clinic_filter = " AND ur.clinic_id::text = :clinic_id"
        params["clinic_id"] = clinic_id

    count_r = await db.execute(
        text(
            "SELECT COUNT(*) FROM users u "
            "INNER JOIN user_roles ur ON ur.user_id = u.id "
            "INNER JOIN roles r ON r.id = ur.role_id "
            "WHERE r.name = 'clinic_admin'"
            f"{clinic_filter}"
        ),
        params,
    )
    total = count_r.scalar() or 0

    r = await db.execute(
        text(
            "SELECT u.id, u.email, u.full_name, u.phone, u.status, u.last_login_at, u.created_at, "
            "ur.clinic_id, c.clinic_name, c.display_name "
            "FROM users u "
            "INNER JOIN user_roles ur ON ur.user_id = u.id "
            "INNER JOIN roles r ON r.id = ur.role_id "
            "LEFT JOIN clinics c ON c.id = ur.clinic_id "
            "WHERE r.name = 'clinic_admin' "
            f"{clinic_filter}"
            " ORDER BY u.created_at DESC OFFSET :offset LIMIT :limit"
        ),
        params,
    )
    rows = r.mappings().all()

    data = [
        {
            "id": str(row["id"]),
            "email": row["email"],
            "full_name": row["full_name"],
            "phone": row["phone"],
            "status": row["status"],
            "clinic_id": str(row["clinic_id"]) if row["clinic_id"] else None,
            "clinic_name": row["clinic_name"] or row["display_name"],
            "last_login_at": row["last_login_at"].isoformat() if row["last_login_at"] else None,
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
async def get_admin(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    r = await db.execute(
        text("SELECT * FROM users WHERE id = :id"), {"id": id}
    )
    row = r.mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Admin not found")

    return {
        "success": True,
        "data": {
            "id": str(row["id"]),
            "email": row["email"],
            "full_name": row["full_name"],
            "phone": row["phone"],
            "status": row["status"],
            "mfa_enabled": row["mfa_enabled"],
            "last_login_at": row["last_login_at"].isoformat() if row["last_login_at"] else None,
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        },
    }


@router.post("", status_code=201)
async def create_admin(
    body: AdminCreateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    now = datetime.now(timezone.utc)
    user_id = str(uuid.uuid4())
    token = str(uuid.uuid4())

    # Check existing
    existing = await db.execute(
        text("SELECT id FROM users WHERE email = :email"), {"email": body.email}
    )
    if existing.mappings().first():
        raise HTTPException(status_code=409, detail="User with this email already exists")

    # Create user
    await db.execute(
        text(
            "INSERT INTO users (id, email, full_name, phone, status, mfa_enabled, created_at, updated_at) "
            "VALUES (:id, :email, :name, :phone, 'inactive', false, :now, :now)"
        ),
        {"id": user_id, "email": body.email, "name": body.full_name, "phone": body.phone, "now": now},
    )

    # Find or create super_admin role
    role_row = await db.execute(text("SELECT id FROM roles WHERE name = 'super_admin'"))
    role_obj = role_row.mappings().first()
    if role_obj:
        role_id = str(role_obj["id"])
    else:
        role_id = str(uuid.uuid4())
        await db.execute(
            text("INSERT INTO roles (id, name, description, created_at) VALUES (:id, 'super_admin', 'Super Administrator', :now)"),
            {"id": role_id, "now": now},
        )

    # Assign role
    await db.execute(
        text("INSERT INTO user_roles (id, user_id, role_id) VALUES (:id, :uid, :rid)"),
        {"id": str(uuid.uuid4()), "uid": user_id, "rid": role_id},
    )

    # Create invitation
    invitation_id = str(uuid.uuid4())
    await db.execute(
        text(
            "INSERT INTO invitations (id, email, role, token, expires_at, invited_by, created_at) "
            "VALUES (:id, :email, 'super_admin', :token, :expires, :invited_by, :now)"
        ),
        {
            "id": invitation_id, "email": body.email, "token": token,
            "expires": invite_expires_at(now),
            "invited_by": current_user.get("user_id"), "now": now,
        },
    )

    await db.commit()
    queue_invite_email(invitation_id)

    return {
        "success": True,
        "data": {"user_id": user_id, "invitation_token": token, "message": "Admin created"},
    }


@router.patch("/{id}")
async def update_admin(
    id: str,
    body: AdminUpdateBody,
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
    sql = f"UPDATE users SET {', '.join(updates)} WHERE id = :id"
    await db.execute(text(sql), params)
    await db.commit()

    return {"success": True, "data": {"message": "Admin updated"}}


@router.post("/{id}/deactivate")
async def deactivate_admin(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await db.execute(
        text("UPDATE users SET status = 'inactive', updated_at = :now WHERE id = :id"),
        {"id": id, "now": datetime.now(timezone.utc)},
    )
    await db.commit()
    return {"success": True, "data": {"message": "Admin deactivated"}}


@router.post("/{id}/resend-invite")
async def resend_invite(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    # Get user email
    r = await db.execute(text("SELECT email FROM users WHERE id = :id"), {"id": id})
    user = r.mappings().first()
    if not user:
        raise HTTPException(status_code=404, detail="Admin not found")

    now = datetime.now(timezone.utc)
    token = str(uuid.uuid4())
    invitation_id = str(uuid.uuid4())

    await db.execute(
        text(
            "INSERT INTO invitations (id, email, role, token, expires_at, invited_by, created_at) "
            "VALUES (:id, :email, 'super_admin', :token, :expires, :invited_by, :now)"
        ),
        {
            "id": invitation_id, "email": user["email"], "token": token,
            "expires": invite_expires_at(now),
            "invited_by": current_user.get("user_id"), "now": now,
        },
    )
    await db.commit()
    queue_invite_email(invitation_id)

    return {"success": True, "data": {"message": "Invitation resent", "token": token}}
