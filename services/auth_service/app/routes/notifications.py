from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from shared.db import get_db
from shared.auth import get_current_user
from shared.utils import paginate
from app.models import Notification

NOTIFICATIONS_RESPONSE_EXAMPLE = {
    "success": True,
    "data": [
        {
            "id": "f1d4f7c6-0a89-4c64-9e6d-1b3a7b0a24f9",
            "title": "Access request",
            "message": "A new access request is pending review.",
            "type": "access_request",
            "is_read": False,
            "entity_type": "access_request",
            "entity_id": "9fef2e1e-4b89-4a61-b0e5-43700b20b5d5",
            "created_at": "2026-05-21T08:00:00Z",
        }
    ],
    "meta": {"page": 1, "limit": 20, "total": 1},
}

router = APIRouter(
    tags=["notifications"],
    responses={
        200: {
            "content": {"application/json": {"example": NOTIFICATIONS_RESPONSE_EXAMPLE}}
        }
    },
)


@router.get("/notifications")
async def list_notifications(
    is_read: bool | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")

    # Base query
    query = select(Notification).where(Notification.user_id == user_id)
    count_query = select(func.count()).select_from(Notification).where(
        Notification.user_id == user_id
    )

    if is_read is not None:
        query = query.where(Notification.is_read == is_read)
        count_query = count_query.where(Notification.is_read == is_read)

    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Paginate and fetch
    query = query.order_by(Notification.created_at.desc())
    query = paginate(query, page, limit)
    result = await db.execute(query)
    notifications = result.scalars().all()

    data = [
        {
            "id": str(n.id),
            "title": n.title,
            "message": n.message,
            "type": n.type,
            "is_read": n.is_read,
            "entity_type": n.entity_type,
            "entity_id": str(n.entity_id) if n.entity_id else None,
            "created_at": n.created_at.isoformat(),
        }
        for n in notifications
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.post("/notifications/{id}/read")
async def mark_notification_read(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        select(Notification).where(
            Notification.id == id, Notification.user_id == user_id
        )
    )
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    notification.is_read = True
    await db.commit()

    return {"success": True, "data": {"message": "Notification marked as read"}}
