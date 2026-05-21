from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from shared.db import get_db
from shared.auth import require_role
from shared.utils import paginate
from app.models import AnalysisCase, CaseStatus
from app.tasks import export_case_history
import uuid

CASE_ADMIN_RESPONSE_EXAMPLE = {
    "success": True,
    "data": [
        {
            "id": "c3d9b6f2-9c75-4f9d-bdcb-72c3f1c8d4ea",
            "clinic_id": "7e3a35b9-3b28-4d8b-89a8-73d7f836af5f",
            "clinician_id": "a6a1f4d0-4c6d-4a20-8f3a-2c6a2b8f5c2b",
            "status": "completed",
            "predicted_condition": "eczema",
            "confidence_score": 0.93,
            "risk_level": "low",
            "created_at": "2026-05-21T08:00:00Z",
        }
    ],
    "meta": {"page": 1, "limit": 20, "total": 1},
}

router = APIRouter(
    prefix="/admin",
    tags=["clinic-admin-cases"],
    responses={
        200: {"content": {"application/json": {"example": CASE_ADMIN_RESPONSE_EXAMPLE}}}
    },
)


@router.get("/analyses")
async def list_clinic_analyses(
    clinician_id: str | None = Query(None),
    condition: str | None = Query(None),
    status: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        raise HTTPException(status_code=400, detail="No clinic associated")

    query = select(AnalysisCase).where(AnalysisCase.clinic_id == clinic_id)
    count_q = select(func.count()).select_from(AnalysisCase).where(
        AnalysisCase.clinic_id == clinic_id
    )

    if clinician_id:
        query = query.where(AnalysisCase.clinician_id == clinician_id)
        count_q = count_q.where(AnalysisCase.clinician_id == clinician_id)
    if condition:
        query = query.where(AnalysisCase.predicted_condition.ilike(f"%{condition}%"))
        count_q = count_q.where(AnalysisCase.predicted_condition.ilike(f"%{condition}%"))
    if status:
        query = query.where(AnalysisCase.status == status)
        count_q = count_q.where(AnalysisCase.status == status)
    if date_from:
        from datetime import datetime
        query = query.where(AnalysisCase.created_at >= datetime.fromisoformat(date_from))
        count_q = count_q.where(AnalysisCase.created_at >= datetime.fromisoformat(date_from))
    if date_to:
        from datetime import datetime
        query = query.where(AnalysisCase.created_at <= datetime.fromisoformat(date_to))
        count_q = count_q.where(AnalysisCase.created_at <= datetime.fromisoformat(date_to))

    total_result = await db.execute(count_q)
    total = total_result.scalar() or 0

    query = query.order_by(AnalysisCase.created_at.desc())
    query = paginate(query, page, limit)
    result = await db.execute(query)
    cases = result.scalars().all()

    data = [
        {
            "id": str(c.id),
            "clinic_id": str(c.clinic_id),
            "clinician_id": str(c.clinician_id),
            "status": c.status.value if c.status else None,
            "predicted_condition": c.predicted_condition,
            "confidence_score": c.confidence_score,
            "risk_level": c.risk_level.value if c.risk_level else None,
            "iqa_score": c.iqa_score,
            "iqa_passed": c.iqa_passed,
            "created_at": c.created_at.isoformat(),
        }
        for c in cases
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/dashboard/summary")
async def admin_dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        raise HTTPException(status_code=400, detail="No clinic associated")

    # Total cases
    total_result = await db.execute(
        select(func.count()).select_from(AnalysisCase).where(
            AnalysisCase.clinic_id == clinic_id
        )
    )
    total_cases = total_result.scalar() or 0

    # Total clinicians
    clinician_result = await db.execute(
        select(func.count(func.distinct(AnalysisCase.clinician_id))).where(
            AnalysisCase.clinic_id == clinic_id
        )
    )
    total_clinicians = clinician_result.scalar() or 0

    # Avg confidence
    avg_result = await db.execute(
        select(func.avg(AnalysisCase.confidence_score)).where(
            AnalysisCase.clinic_id == clinic_id,
            AnalysisCase.confidence_score.isnot(None),
        )
    )
    avg_confidence = avg_result.scalar()
    avg_confidence = round(float(avg_confidence), 4) if avg_confidence else 0.0

    # IQA fail rate
    iqa_fail_result = await db.execute(
        select(func.count()).select_from(AnalysisCase).where(
            AnalysisCase.clinic_id == clinic_id,
            AnalysisCase.iqa_passed == False,
        )
    )
    iqa_failures = iqa_fail_result.scalar() or 0
    iqa_fail_rate = round(iqa_failures / total_cases * 100, 2) if total_cases > 0 else 0.0

    # Pending reviews
    pending_result = await db.execute(
        text(
            "SELECT COUNT(*) FROM analysis_cases ac "
            "WHERE ac.clinic_id = :cid AND ac.status = 'completed' "
            "AND NOT EXISTS (SELECT 1 FROM case_reviews cr WHERE cr.case_id = ac.id)"
        ),
        {"cid": str(clinic_id)},
    )
    pending_reviews = pending_result.scalar() or 0

    return {
        "success": True,
        "data": {
            "total_cases": total_cases,
            "total_clinicians": total_clinicians,
            "avg_confidence": avg_confidence,
            "iqa_fail_rate": iqa_fail_rate,
            "pending_reviews": pending_reviews,
        },
    }


@router.get("/reports/fairness")
async def fairness_report(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        raise HTTPException(status_code=400, detail="No clinic associated")

    result = await db.execute(
        text(
            "SELECT risk_level, COUNT(*) as count FROM analysis_cases "
            "WHERE clinic_id = :cid AND risk_level IS NOT NULL "
            "GROUP BY risk_level"
        ),
        {"cid": str(clinic_id)},
    )
    rows = result.mappings().all()
    data = {row["risk_level"]: row["count"] for row in rows}

    return {"success": True, "data": data}


@router.get("/reports/activity")
async def activity_report(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        raise HTTPException(status_code=400, detail="No clinic associated")

    count_q = select(func.count()).select_from(AnalysisCase).where(
        AnalysisCase.clinic_id == clinic_id
    )
    total_result = await db.execute(count_q)
    total = total_result.scalar() or 0

    query = (
        select(AnalysisCase)
        .where(AnalysisCase.clinic_id == clinic_id)
        .order_by(AnalysisCase.created_at.desc())
    )
    query = paginate(query, page, limit)
    result = await db.execute(query)
    cases = result.scalars().all()

    data = [
        {
            "id": str(c.id),
            "clinician_id": str(c.clinician_id),
            "status": c.status.value if c.status else None,
            "predicted_condition": c.predicted_condition,
            "confidence_score": c.confidence_score,
            "risk_level": c.risk_level.value if c.risk_level else None,
            "created_at": c.created_at.isoformat(),
        }
        for c in cases
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/reports/export")
async def export_report(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinic_admin")),
):
    clinic_id = current_user.get("clinic_id")
    user_id = current_user.get("user_id")

    export_case_history.delay(str(user_id), str(clinic_id))

    return {
        "success": True,
        "data": {"task_id": str(uuid.uuid4()), "status": "queued"},
    }
