from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from shared.db import get_db
from shared.auth import require_role
from shared.utils import paginate
from app.models import AuditLog

REPORTS_RESPONSE_EXAMPLE = {
    "success": True,
    "data": {
        "total_cases": 1280,
        "avg_confidence": 0.91,
        "top_conditions": [{"condition": "eczema", "count": 340}],
        "total_clinics": 12,
        "total_users": 540,
    },
}

router = APIRouter(
    prefix="/super-admin",
    tags=["super-admin-reports"],
    responses={
        200: {"content": {"application/json": {"example": REPORTS_RESPONSE_EXAMPLE}}}
    },
)


@router.get("/reports/system")
async def system_report(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    # Total cases
    r = await db.execute(text("SELECT COUNT(*) FROM analysis_cases"))
    total_cases = r.scalar() or 0

    # Avg confidence
    r = await db.execute(
        text("SELECT AVG(confidence_score) FROM analysis_cases WHERE confidence_score IS NOT NULL")
    )
    avg_confidence = r.scalar()
    avg_confidence = round(float(avg_confidence), 4) if avg_confidence else 0.0

    # Top conditions
    r = await db.execute(
        text(
            "SELECT predicted_condition, COUNT(*) as count FROM analysis_cases "
            "WHERE predicted_condition IS NOT NULL "
            "GROUP BY predicted_condition ORDER BY count DESC LIMIT 10"
        )
    )
    top_conditions = [
        {"condition": row["predicted_condition"], "count": row["count"]}
        for row in r.mappings().all()
    ]

    # Total clinics
    r = await db.execute(text("SELECT COUNT(*) FROM clinics"))
    total_clinics = r.scalar() or 0

    # Total users
    r = await db.execute(text("SELECT COUNT(*) FROM users"))
    total_users = r.scalar() or 0

    return {
        "success": True,
        "data": {
            "total_cases": total_cases,
            "avg_confidence": avg_confidence,
            "top_conditions": top_conditions,
            "total_clinics": total_clinics,
            "total_users": total_users,
        },
    }


@router.get("/reports/fairness")
async def fairness_report(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    r = await db.execute(
        text(
            "SELECT risk_level, COUNT(*) as count FROM analysis_cases "
            "WHERE risk_level IS NOT NULL GROUP BY risk_level"
        )
    )
    rows = r.mappings().all()
    data = {row["risk_level"]: row["count"] for row in rows}

    return {"success": True, "data": data}


@router.get("/activity")
async def activity_log(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    count_q = select(func.count()).select_from(AuditLog)
    total_result = await db.execute(count_q)
    total = total_result.scalar() or 0

    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    query = paginate(query, page, limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    data = [
        {
            "id": str(log.id),
            "actor_id": str(log.actor_id),
            "actor_role": log.actor_role,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": str(log.resource_id) if log.resource_id else None,
            "clinic_id": str(log.clinic_id) if log.clinic_id else None,
            "ip_address": log.ip_address,
            "metadata": log.metadata_,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }
