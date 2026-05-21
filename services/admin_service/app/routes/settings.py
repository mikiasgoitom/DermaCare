from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared.db import get_db
from shared.auth import require_role
from app.models import SystemSetting
from datetime import datetime, timezone

SETTINGS_RESPONSE_EXAMPLE = {
    "success": True,
    "data": {"maintenance_mode": False, "mfa_required": True},
}

router = APIRouter(
    prefix="/super-admin/settings",
    tags=["super-admin-settings"],
    responses={
        200: {"content": {"application/json": {"example": SETTINGS_RESPONSE_EXAMPLE}}}
    },
)


async def _get_settings(db: AsyncSession, key_prefix: str) -> dict:
    result = await db.execute(
        select(SystemSetting).where(SystemSetting.key.like(f"{key_prefix}.%"))
    )
    settings = result.scalars().all()
    return {s.key.replace(f"{key_prefix}.", ""): s.value for s in settings}


async def _update_settings(db: AsyncSession, key_prefix: str, data: dict, user_id: str):
    for key, value in data.items():
        full_key = f"{key_prefix}.{key}"
        existing = await db.execute(
            select(SystemSetting).where(SystemSetting.key == full_key)
        )
        setting = existing.scalar_one_or_none()
        if setting:
            setting.value = value
            setting.updated_by = user_id
            setting.updated_at = datetime.now(timezone.utc)
        else:
            db.add(SystemSetting(key=full_key, value=value, updated_by=user_id))
    await db.commit()


# ---------- Platform ----------

@router.get("/platform")
async def get_platform_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    data = await _get_settings(db, "platform")
    return {"success": True, "data": data}


@router.patch("/platform")
async def update_platform_settings(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await _update_settings(db, "platform", body, current_user.get("user_id"))
    return {"success": True, "data": {"message": "Platform settings updated"}}


# ---------- Security ----------

@router.get("/security")
async def get_security_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    data = await _get_settings(db, "security")
    return {"success": True, "data": data}


@router.patch("/security")
async def update_security_settings(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await _update_settings(db, "security", body, current_user.get("user_id"))
    return {"success": True, "data": {"message": "Security settings updated"}}


# ---------- Model ----------

@router.get("/model")
async def get_model_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    data = await _get_settings(db, "model")
    return {"success": True, "data": data}


@router.patch("/model")
async def update_model_settings(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await _update_settings(db, "model", body, current_user.get("user_id"))
    return {"success": True, "data": {"message": "Model settings updated"}}


# ---------- Billing ----------

@router.get("/billing")
async def get_billing_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    data = await _get_settings(db, "billing")
    return {"success": True, "data": data}


@router.patch("/billing")
async def update_billing_settings(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await _update_settings(db, "billing", body, current_user.get("user_id"))
    return {"success": True, "data": {"message": "Billing settings updated"}}


# ---------- Notifications ----------

@router.get("/notifications")
async def get_notification_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    data = await _get_settings(db, "notifications")
    return {"success": True, "data": data}


@router.patch("/notifications")
async def update_notification_settings(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("super_admin")),
):
    await _update_settings(db, "notifications", body, current_user.get("user_id"))
    return {"success": True, "data": {"message": "Notification settings updated"}}


# ---------- About ----------

@router.get("/about")
async def get_about(
    current_user: dict = Depends(require_role("super_admin")),
):
    return {
        "success": True,
        "data": {
            "name": "DermaCare",
            "version": "1.0.0",
            "description": "Dermatological Clinical Decision Support System",
            "environment": "development",
            "api_version": "v1",
            "license": "Proprietary",
        },
    }
