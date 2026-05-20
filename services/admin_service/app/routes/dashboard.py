from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from shared.db import get_db
from shared.auth import require_role

router = APIRouter(prefix="/super-admin", tags=["super-admin-dashboard"])


@router.get("/dashboard/summary")
async def dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    # Total clinics
    r = await db.execute(text("SELECT COUNT(*) FROM clinics"))
    total_clinics = r.scalar() or 0

    # Total users
    r = await db.execute(text("SELECT COUNT(*) FROM users"))
    total_users = r.scalar() or 0

    # Total analyses
    r = await db.execute(text("SELECT COUNT(*) FROM analysis_cases"))
    total_analyses = r.scalar() or 0

    # Active clinics
    r = await db.execute(text("SELECT COUNT(*) FROM clinics WHERE status = 'active'"))
    active_clinics = r.scalar() or 0

    # Suspended clinics
    r = await db.execute(text("SELECT COUNT(*) FROM clinics WHERE status = 'suspended'"))
    suspended_clinics = r.scalar() or 0

    return {
        "success": True,
        "data": {
            "total_clinics": total_clinics,
            "total_users": total_users,
            "total_analyses": total_analyses,
            "active_clinics": active_clinics,
            "suspended_clinics": suspended_clinics,
            "platform_uptime": "99.8%",
        },
    }
