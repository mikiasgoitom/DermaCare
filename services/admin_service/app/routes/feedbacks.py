from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from shared.auth import require_role
from shared.db import get_db

FEEDBACKS_RESPONSE_EXAMPLE = {
    "success": True,
    "data": [
        {
            "id": "3a8a3f1a-0d19-4fa7-8c18-3f6d2f4c51f0",
            "category": "AI Diagnosis Accuracy",
            "rating": 4,
            "message": "The prediction matched my assessment.",
            "case_id": "case-1",
            "is_anonymous": False,
            "status": "pending",
            "admin_response": None,
            "clinician_name": "Dr. Amina Tesfaye",
            "clinician_email": "amina@example.com",
            "clinic_name": "DermaCare Clinic",
            "created_at": "2026-05-22T12:00:00Z",
        }
    ],
    "meta": {"page": 1, "limit": 20, "total": 1},
}

router = APIRouter(
    prefix="/super-admin",
    tags=["super-admin-feedbacks"],
    responses={
        200: {"content": {"application/json": {"example": FEEDBACKS_RESPONSE_EXAMPLE}}}
    },
)


@router.get("/feedbacks")
async def list_feedbacks(
    status: str | None = Query(None),
    category: str | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    params: dict = {"offset": (page - 1) * limit, "limit": limit}
    conditions = ["1=1"]

    if status:
        conditions.append("f.status::text = :status")
        params["status"] = status.strip().lower()

    if category:
        conditions.append("LOWER(f.category) = LOWER(:category)")
        params["category"] = category.strip()

    if search:
        conditions.append(
            "(LOWER(f.message) LIKE LOWER(:search) OR LOWER(f.category) LIKE LOWER(:search) "
            "OR LOWER(COALESCE(u.full_name, '')) LIKE LOWER(:search) OR LOWER(COALESCE(u.email, '')) LIKE LOWER(:search))"
        )
        params["search"] = f"%{search.strip()}%"

    where_clause = " AND ".join(conditions)

    count_result = await db.execute(
        text(
            "SELECT COUNT(*) FROM feedback f "
            "LEFT JOIN users u ON u.id::text = f.clinician_id::text "
            f"WHERE {where_clause}"
        ),
        params,
    )
    total = count_result.scalar() or 0

    result = await db.execute(
        text(
            "SELECT f.id, f.category, f.rating, f.message, f.case_id, f.is_anonymous, f.status, "
            "f.admin_response, f.created_at, u.full_name AS clinician_name, u.email AS clinician_email, "
            "c.clinic_name, ac.predicted_condition AS case_condition "
            "FROM feedback f "
            "LEFT JOIN users u ON u.id::text = f.clinician_id::text "
            "LEFT JOIN clinics c ON c.id::text = f.clinic_id::text "
            "LEFT JOIN analysis_cases ac ON ac.id::text = f.case_id::text "
            f"WHERE {where_clause} "
            "ORDER BY f.created_at DESC OFFSET :offset LIMIT :limit"
        ),
        params,
    )
    rows = result.mappings().all()

    data = [
        {
            "id": str(row["id"]),
            "category": row["category"],
            "rating": int(row["rating"] or 0),
            "message": row["message"],
            "case_id": str(row["case_id"]) if row["case_id"] else None,
            "is_anonymous": bool(row["is_anonymous"]),
            "status": row["status"],
            "admin_response": row["admin_response"],
            "clinician_name": None if row["is_anonymous"] else row["clinician_name"],
            "clinician_email": None if row["is_anonymous"] else row["clinician_email"],
            "clinic_name": row["clinic_name"],
            "case_condition": row["case_condition"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        for row in rows
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }