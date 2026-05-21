from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db import get_db
from shared.auth import require_role
from shared.utils import file_save
from app.models import AccessRequest
from app.tasks import send_access_request_notification
import uuid
import os
from pydantic import BaseModel
from typing import Optional

CLINICIAN_RESPONSE_EXAMPLE = {
    "success": True,
    "data": {
        "id": "9fef2e1e-4b89-4a61-b0e5-43700b20b5d5",
        "clinic_id": "7e3a35b9-3b28-4d8b-89a8-73d7f836af5f",
        "status": "pending",
        "message": "Access request submitted",
    },
}

router = APIRouter(
    prefix="/clinician",
    tags=["clinician"],
    responses={
        200: {
            "content": {"application/json": {"example": CLINICIAN_RESPONSE_EXAMPLE}}
        }
    },
)


class AccessRequestBody(BaseModel):
    clinic_id: str
    license_number: Optional[str] = None
    institution: Optional[str] = None
    role_requested: str
    department: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "clinic_id": "7e3a35b9-3b28-4d8b-89a8-73d7f836af5f",
                "license_number": "LIC-123",
                "institution": "Derma Institute",
                "role_requested": "clinician",
                "department": "Dermatology",
            }
        }
    }


@router.post("/access-request")
async def create_access_request(
    body: AccessRequestBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")

    access_req = AccessRequest(
        user_id=user_id,
        clinic_id=body.clinic_id,
        license_number=body.license_number,
        institution=body.institution,
        role_requested=body.role_requested,
        department=body.department,
        status="pending",
    )
    db.add(access_req)
    await db.commit()
    await db.refresh(access_req)

    send_access_request_notification.delay(str(access_req.id))

    return {
        "success": True,
        "data": {
            "id": str(access_req.id),
            "clinic_id": str(access_req.clinic_id),
            "status": "pending",
            "message": "Access request submitted",
        },
    }
