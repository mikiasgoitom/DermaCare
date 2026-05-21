import asyncio
import uuid
from datetime import datetime, timezone

import bcrypt
from sqlalchemy import select

from shared.db import SessionLocal
from app.models import User, Role, UserRole, UserStatus


SEED_USERS = [
    {
        "email": "admin@hospital.et",
        "password": "Admin12345678",
        "full_name": "Hospital Admin",
        "role": "clinic_admin",
        "clinic_id": None,
    },
    {
        "email": "superadmin@dermacare.com",
        "password": "ChangeMe123!",
        "full_name": "Super Admin",
        "role": "super_admin",
        "clinic_id": None,
    },
]


async def ensure_role(session, role_name: str) -> Role:
    result = await session.execute(select(Role).where(Role.name == role_name))
    role = result.scalar_one_or_none()
    if role:
        return role

    role = Role(name=role_name, description=f"{role_name} role")
    session.add(role)
    await session.flush()
    return role


async def seed_users() -> None:
    async with SessionLocal() as session:
        for entry in SEED_USERS:
            result = await session.execute(select(User).where(User.email == entry["email"]))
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

            role = await ensure_role(session, entry["role"])

            role_link = await session.execute(
                select(UserRole).where(
                    UserRole.user_id == user.id,
                    UserRole.role_id == role.id,
                )
            )
            existing_link = role_link.scalar_one_or_none()
            if not existing_link:
                session.add(
                    UserRole(
                        user_id=user.id,
                        role_id=role.id,
                        clinic_id=entry["clinic_id"],
                    )
                )

        await session.commit()


def main() -> None:
    asyncio.run(seed_users())


if __name__ == "__main__":
    main()
