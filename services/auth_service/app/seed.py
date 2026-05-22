import asyncio
import uuid
from datetime import datetime, timezone

import bcrypt
from sqlalchemy import select, text

from shared.db import SessionLocal
from shared.role_constants import (
    CLINICIAN_ROLE_ID,
    CLINIC_ADMIN_ROLE_ID,
    ROLE_CLINICIAN,
    ROLE_CLINIC_ADMIN,
    ROLE_SUPER_ADMIN,
    SEED_ROLES,
    SUPER_ADMIN_ROLE_ID,
)
from app.models import User, Role, UserRole, UserStatus

DEMO_CLINIC_ID = uuid.UUID("22222222-2222-4222-8222-222222220001")


SEED_USERS = [
    {
        "email": "admin@hospital.et",
        "password": "Admin12345678",
        "full_name": "Hospital Admin",
        "role": ROLE_CLINIC_ADMIN,
        "role_id": CLINIC_ADMIN_ROLE_ID,
        "clinic_id": DEMO_CLINIC_ID,
    },
    {
        "email": "superadmin@dermacare.com",
        "password": "ChangeMe123!",
        "full_name": "Super Admin",
        "role": ROLE_SUPER_ADMIN,
        "role_id": SUPER_ADMIN_ROLE_ID,
        "clinic_id": None,
    },
    {
        "email": "clinician@hospital.et",
        "password": "Clinician123!",
        "full_name": "Demo Clinician",
        "role": ROLE_CLINICIAN,
        "role_id": CLINICIAN_ROLE_ID,
        "clinic_id": DEMO_CLINIC_ID,
    },
]


async def seed_roles(session) -> None:
    now = datetime.now(timezone.utc)
    for role_id, name, description in SEED_ROLES:
        existing = await session.execute(select(Role).where(Role.name == name))
        if existing.scalar_one_or_none():
            continue
        session.add(
            Role(
                id=role_id,
                name=name,
                description=description,
                created_at=now,
            )
        )
    await session.flush()


async def seed_demo_clinic(session) -> None:
    now = datetime.now(timezone.utc)
    row = await session.execute(
        text("SELECT id FROM clinics WHERE id = :id"),
        {"id": str(DEMO_CLINIC_ID)},
    )
    if row.mappings().first():
        return

    await session.execute(
        text(
            "INSERT INTO clinics (id, clinic_name, display_name, status, created_at, updated_at) "
            "VALUES (:id, :name, :display, 'active', :now, :now)"
        ),
        {
            "id": str(DEMO_CLINIC_ID),
            "name": "Demo Dermatology Clinic",
            "display": "Demo Clinic",
            "now": now,
        },
    )


async def ensure_user_role(
    session,
    *,
    user: User,
    role_id: uuid.UUID,
    role_name: str,
    clinic_id: uuid.UUID | None,
) -> None:
    query = select(UserRole).where(
        UserRole.user_id == user.id,
        UserRole.role_id == role_id,
    )
    if clinic_id is None:
        query = query.where(UserRole.clinic_id.is_(None))
    else:
        query = query.where(UserRole.clinic_id == clinic_id)

    existing = await session.execute(query)
    if existing.scalar_one_or_none():
        return

    session.add(
        UserRole(
            user_id=user.id,
            role_id=role_id,
            clinic_id=clinic_id,
        )
    )
    await session.flush()


async def ensure_clinic_member(
    session,
    *,
    user_id: uuid.UUID,
    clinic_id: uuid.UUID,
    role_id: uuid.UUID,
    department: str | None = "General Dermatology",
) -> None:
    now = datetime.now(timezone.utc)
    row = await session.execute(
        text(
            "SELECT id FROM clinic_members WHERE user_id = :uid AND clinic_id = :cid"
        ),
        {"uid": str(user_id), "cid": str(clinic_id)},
    )
    if row.mappings().first():
        await session.execute(
            text(
                "UPDATE clinic_members SET role_id = :role_id, status = 'active', "
                "invite_state = 'accepted', joined_at = COALESCE(joined_at, :now), updated_at = :now "
                "WHERE user_id = :uid AND clinic_id = :cid"
            ),
            {
                "role_id": str(role_id),
                "uid": str(user_id),
                "cid": str(clinic_id),
                "now": now,
            },
        )
        return

    await session.execute(
        text(
            "INSERT INTO clinic_members "
            "(id, clinic_id, user_id, role_id, department, status, invite_state, joined_at, created_at, updated_at) "
            "VALUES (:id, :cid, :uid, :role_id, :department, 'active', 'accepted', :now, :now, :now)"
        ),
        {
            "id": str(uuid.uuid4()),
            "cid": str(clinic_id),
            "uid": str(user_id),
            "role_id": str(role_id),
            "department": department,
            "now": now,
        },
    )


async def seed_users() -> None:
    async with SessionLocal() as session:
        await seed_roles(session)
        await seed_demo_clinic(session)

        for entry in SEED_USERS:
            result = await session.execute(
                select(User).where(User.email == entry["email"])
            )
            user = result.scalar_one_or_none()

            if not user:
                password_hash = bcrypt.hashpw(
                    entry["password"].encode(), bcrypt.gensalt()
                ).decode()
                user = User(
                    id=uuid.uuid4(),
                    email=entry["email"],
                    password_hash=password_hash,
                    full_name=entry["full_name"],
                    status=UserStatus.active,
                    mfa_enabled=False,
                    accepted_terms_at=datetime.now(timezone.utc),
                )
                session.add(user)
                await session.flush()

            await ensure_user_role(
                session,
                user=user,
                role_id=entry["role_id"],
                role_name=entry["role"],
                clinic_id=entry["clinic_id"],
            )

            if entry["clinic_id"] is not None:
                await ensure_clinic_member(
                    session,
                    user_id=user.id,
                    clinic_id=entry["clinic_id"],
                    role_id=entry["role_id"],
                )

        await session.commit()


def main() -> None:
    asyncio.run(seed_users())


if __name__ == "__main__":
    main()
