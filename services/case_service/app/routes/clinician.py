from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func, text
from shared.db import get_db
from shared.auth import require_role
from shared.utils import paginate
from app.models import (
    AnalysisCase, AnalysisImage, AnalysisPrediction, AnalysisReport,
    CaseReview, Feedback, CaseStatus, ReviewStatus, FeedbackStatus,
)
from app.tasks import generate_pdf_report, export_case_history
import httpx
import uuid
import os
import bcrypt
import pyotp
from datetime import datetime, timezone
from pydantic import BaseModel
from typing import Optional

CASE_CLINICIAN_RESPONSE_EXAMPLE = {
    "success": True,
    "data": {
        "id": "c3d9b6f2-9c75-4f9d-bdcb-72c3f1c8d4ea",
        "status": "completed",
        "predicted_condition": "eczema",
        "confidence_score": 0.93,
        "risk_level": "low",
        "iqa_score": 98.2,
        "iqa_passed": True,
    },
}

router = APIRouter(
    prefix="/clinician",
    tags=["clinician"],
    responses={
        200: {
            "content": {"application/json": {"example": CASE_CLINICIAN_RESPONSE_EXAMPLE}}
        }
    },
)


# ---------- Request Bodies ----------

class ReviewBody(BaseModel):
    status: ReviewStatus  # reviewed / flagged / follow_up_required
    clinical_notes: Optional[str] = None
    secondary_review_requested: bool = False

    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "reviewed",
                "clinical_notes": "Looks benign",
                "secondary_review_requested": False,
            }
        }
    }


class FeedbackBody(BaseModel):
    category: str
    rating: int
    message: str
    case_id: Optional[str] = None
    is_anonymous: bool = False

    model_config = {
        "json_schema_extra": {
            "example": {
                "category": "usability",
                "rating": 5,
                "message": "Great tool",
                "case_id": None,
                "is_anonymous": False,
            }
        }
    }


class ProfileUpdateBody(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {"full_name": "Clinician User", "phone": "+251900000000"}
        }
    }


class PreferencesUpdateBody(BaseModel):
    model_confidence_threshold: Optional[float] = None
    notification_preferences: Optional[dict] = None
    branding: Optional[dict] = None
    language: Optional[str] = None
    timezone: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "model_confidence_threshold": 0.75,
                "language": "en",
                "timezone": "Africa/Addis_Ababa",
            }
        }
    }


class PasswordChangeBody(BaseModel):
    current_password: str
    new_password: str

    model_config = {
        "json_schema_extra": {
            "example": {"current_password": "Admin12345678", "new_password": "ChangeMe123!"}
        }
    }


class MFAVerifyBody(BaseModel):
    code: str

    model_config = {"json_schema_extra": {"example": {"code": "123456"}}}


# ---------- Dashboard ----------

@router.get("/dashboard/summary")
async def dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    clinic_id = current_user.get("clinic_id")

    # Total analyses
    total_result = await db.execute(
        select(func.count()).select_from(AnalysisCase).where(
            AnalysisCase.clinician_id == user_id
        )
    )
    total_analyses = total_result.scalar() or 0

    # Pending reviews: completed cases without a review
    pending_result = await db.execute(
        text(
            "SELECT COUNT(*) FROM analysis_cases ac "
            "WHERE ac.clinician_id = :uid AND ac.status = 'completed' "
            "AND NOT EXISTS (SELECT 1 FROM case_reviews cr WHERE cr.case_id = ac.id)"
        ),
        {"uid": str(user_id)},
    )
    pending_reviews = pending_result.scalar() or 0

    # Average confidence
    avg_result = await db.execute(
        select(func.avg(AnalysisCase.confidence_score)).where(
            AnalysisCase.clinician_id == user_id,
            AnalysisCase.confidence_score.isnot(None),
        )
    )
    avg_confidence = avg_result.scalar()
    avg_confidence = round(float(avg_confidence), 4) if avg_confidence else 0.0

    # Last 5 cases
    recent_result = await db.execute(
        select(AnalysisCase)
        .where(AnalysisCase.clinician_id == user_id)
        .order_by(AnalysisCase.created_at.desc())
        .limit(5)
    )
    recent_cases = recent_result.scalars().all()

    recent_data = [
        {
            "id": str(c.id),
            "status": c.status.value if c.status else None,
            "predicted_condition": c.predicted_condition,
            "confidence_score": c.confidence_score,
            "risk_level": c.risk_level.value if c.risk_level else None,
            "created_at": c.created_at.isoformat(),
        }
        for c in recent_cases
    ]

    return {
        "success": True,
        "data": {
            "total_analyses": total_analyses,
            "pending_reviews": pending_reviews,
            "avg_confidence": avg_confidence,
            "system_uptime": "99.8%",
            "recent_cases": recent_data,
        },
    }


# ---------- Analyses ----------

@router.get("/analyses")
async def list_analyses(
    condition: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    clinic_id = current_user.get("clinic_id")

    query = select(AnalysisCase).where(AnalysisCase.clinician_id == user_id)
    count_q = select(func.count()).select_from(AnalysisCase).where(
        AnalysisCase.clinician_id == user_id
    )

    if clinic_id:
        query = query.where(AnalysisCase.clinic_id == clinic_id)
        count_q = count_q.where(AnalysisCase.clinic_id == clinic_id)
    if condition:
        query = query.where(AnalysisCase.predicted_condition.ilike(f"%{condition}%"))
        count_q = count_q.where(AnalysisCase.predicted_condition.ilike(f"%{condition}%"))
    if min_confidence is not None:
        query = query.where(AnalysisCase.confidence_score >= min_confidence)
        count_q = count_q.where(AnalysisCase.confidence_score >= min_confidence)
    if status:
        query = query.where(AnalysisCase.status == status)
        count_q = count_q.where(AnalysisCase.status == status)
    if date_from:
        query = query.where(AnalysisCase.created_at >= datetime.fromisoformat(date_from))
        count_q = count_q.where(AnalysisCase.created_at >= datetime.fromisoformat(date_from))
    if date_to:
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


@router.post("/analyses", status_code=201)
async def create_analysis(
    image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    clinic_id = current_user.get("clinic_id")

    # Create case
    case = AnalysisCase(
        clinician_id=user_id,
        clinic_id=clinic_id,
        status=CaseStatus.pending,
    )
    db.add(case)
    await db.flush()

    # Read image bytes
    image_bytes = await image.read()

    # Create image record
    file_key = f"{uuid.uuid4().hex}"
    analysis_image = AnalysisImage(
        case_id=case.id,
        file_key=file_key,
        mime_type=image.content_type,
        file_size_bytes=len(image_bytes),
    )
    db.add(analysis_image)

    # Call AI service
    ai_service_url = os.getenv("AI_SERVICE_URL", "http://ai-service:8004")
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{ai_service_url}/api/v1/inference/predict",
                files={"image": (image.filename, image_bytes, image.content_type)},
            )
            if resp.status_code != 200:
                case.status = CaseStatus.failed
                await db.commit()
                return {
                    "success": False,
                    "error": {"code": "AI_SERVICE_ERROR", "message": f"AI service returned {resp.status_code}"},
                }
            ai_result = resp.json()
    except httpx.RequestError as e:
        case.status = CaseStatus.failed
        await db.commit()
        return {
            "success": False,
            "error": {"code": "AI_SERVICE_UNAVAILABLE", "message": str(e)},
        }

    # Update case with AI results
    iqa_passed = ai_result.get("iqa_passed", False)
    case.iqa_score = ai_result.get("iqa_score")
    case.iqa_passed = iqa_passed

    if not iqa_passed:
        case.status = CaseStatus.failed
        await db.commit()
        await db.refresh(case)
        return {
            "success": True,
            "data": {
                "id": str(case.id),
                "status": "failed",
                "iqa_passed": False,
                "iqa_score": case.iqa_score,
                "iqa_rejection_reason": ai_result.get("iqa_rejection_reason"),
            },
        }

    case.predicted_condition = ai_result.get("predicted_condition")
    case.confidence_score = ai_result.get("confidence_score")
    case.risk_level = ai_result.get("risk_level")
    case.status = CaseStatus.completed

    # Insert predictions
    predictions_data = ai_result.get("predictions", [])
    for pred in predictions_data:
        db.add(AnalysisPrediction(
            case_id=case.id,
            class_id=pred.get("class_id", 0),
            class_name=pred.get("class_name", "unknown"),
            confidence=pred.get("confidence", 0.0),
            bounding_box=pred.get("bounding_box"),
            rank=pred.get("rank", 0),
        ))

    await db.commit()
    await db.refresh(case)

    return {
        "success": True,
        "data": {
            "id": str(case.id),
            "status": case.status.value if case.status is not None else None,
            "predicted_condition": case.predicted_condition,
            "confidence_score": case.confidence_score,
            "risk_level": case.risk_level.value if case.risk_level is not None else None,
            "iqa_score": case.iqa_score,
            "iqa_passed": case.iqa_passed,
            "predictions": predictions_data,
        },
    }


@router.get("/analyses/{id}")
async def get_analysis(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        select(AnalysisCase).where(
            AnalysisCase.id == id, AnalysisCase.clinician_id == user_id
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Get predictions
    preds_result = await db.execute(
        select(AnalysisPrediction)
        .where(AnalysisPrediction.case_id == case.id)
        .order_by(AnalysisPrediction.rank)
    )
    predictions = preds_result.scalars().all()

    # Get review
    review_result = await db.execute(
        select(CaseReview).where(CaseReview.case_id == case.id)
    )
    review = review_result.scalar_one_or_none()

    # Get report
    report_result = await db.execute(
        select(AnalysisReport).where(AnalysisReport.case_id == case.id)
    )
    report = report_result.scalar_one_or_none()

    # Get images
    images_result = await db.execute(
        select(AnalysisImage).where(AnalysisImage.case_id == case.id)
    )
    images = images_result.scalars().all()

    return {
        "success": True,
        "data": {
            "id": str(case.id),
            "clinic_id": str(case.clinic_id),
            "clinician_id": str(case.clinician_id),
            "status": case.status.value if case.status else None,
            "predicted_condition": case.predicted_condition,
            "confidence_score": case.confidence_score,
            "risk_level": case.risk_level.value if case.risk_level is not None else None,
            "iqa_score": case.iqa_score,
            "iqa_passed": case.iqa_passed,
            "notes": case.notes,
            "created_at": case.created_at.isoformat(),
            "updated_at": case.updated_at.isoformat(),
            "images": [
                {
                    "id": str(img.id),
                    "file_key": img.file_key,
                    "mime_type": img.mime_type,
                    "file_size_bytes": img.file_size_bytes,
                }
                for img in images
            ],
            "predictions": [
                {
                    "id": str(p.id),
                    "rank": p.rank,
                    "class_id": p.class_id,
                    "class_name": p.class_name,
                    "confidence": p.confidence,
                    "bounding_box": p.bounding_box,
                }
                for p in predictions
            ],
            "review": {
                "id": str(review.id),
                "status": review.status.value if review.status else None,
                "clinical_notes": review.clinical_notes,
                "secondary_review_requested": review.secondary_review_requested,
                "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None,
            } if review else None,
            "report": {
                "id": str(report.id),
                "report_type": report.report_type.value if report.report_type else None,
                "storage_path": report.storage_path,
                "generated_at": report.generated_at.isoformat() if report.generated_at else None,
            } if report else None,
        },
    }


@router.delete("/analyses/{id}")
async def delete_analysis(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        select(AnalysisCase).where(
            AnalysisCase.id == id, AnalysisCase.clinician_id == user_id
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    if case.status not in (CaseStatus.pending, CaseStatus.failed):
        raise HTTPException(status_code=400, detail="Can only delete pending or failed cases")

    await db.execute(delete(AnalysisCase).where(AnalysisCase.id == id))
    await db.commit()

    return {"success": True, "data": {"message": "Case deleted"}}


@router.get("/analyses/{id}/report")
async def get_or_generate_report(
    id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        select(AnalysisCase).where(
            AnalysisCase.id == id, AnalysisCase.clinician_id == user_id
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Check existing report
    report_result = await db.execute(
        select(AnalysisReport).where(AnalysisReport.case_id == id)
    )
    report = report_result.scalar_one_or_none()

    if report:
        return {
            "success": True,
            "data": {
                "storage_path": report.storage_path,
                "generated_at": report.generated_at.isoformat() if report.generated_at else None,
                "report_type": report.report_type.value if report.report_type else None,
            },
        }

    # Enqueue report generation
    generate_pdf_report.delay(str(id), str(user_id))
    return {
        "success": True,
        "data": {"task_id": str(uuid.uuid4()), "status": "queued"},
    }


@router.post("/analyses/{id}/review")
async def review_analysis(
    id: str,
    body: ReviewBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        select(AnalysisCase).where(
            AnalysisCase.id == id, AnalysisCase.clinician_id == user_id
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    # Upsert review
    review_result = await db.execute(
        select(CaseReview).where(CaseReview.case_id == id)
    )
    review = review_result.scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if review:
        review.status = body.status
        review.clinical_notes = body.clinical_notes
        review.secondary_review_requested = body.secondary_review_requested
        review.reviewed_at = now
    else:
        review = CaseReview(
            case_id=id,
            reviewer_id=user_id,
            status=body.status,
            clinical_notes=body.clinical_notes,
            secondary_review_requested=body.secondary_review_requested,
            reviewed_at=now,
        )
        db.add(review)

    case.status = CaseStatus.reviewed
    await db.commit()

    return {"success": True, "data": {"message": "Review submitted"}}


# ---------- Feedback ----------

@router.get("/feedback")
async def list_feedback(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    query = select(Feedback).where(Feedback.clinician_id == user_id)
    count_q = select(func.count()).select_from(Feedback).where(
        Feedback.clinician_id == user_id
    )

    total_result = await db.execute(count_q)
    total = total_result.scalar() or 0

    query = query.order_by(Feedback.created_at.desc())
    query = paginate(query, page, limit)
    result = await db.execute(query)
    feedbacks = result.scalars().all()

    data = [
        {
            "id": str(f.id),
            "category": f.category,
            "rating": f.rating,
            "message": f.message,
            "case_id": str(f.case_id) if f.case_id else None,
            "is_anonymous": f.is_anonymous,
            "status": f.status.value if f.status else None,
            "admin_response": f.admin_response,
            "created_at": f.created_at.isoformat(),
        }
        for f in feedbacks
    ]

    return {
        "success": True,
        "data": data,
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.post("/feedback", status_code=201)
async def create_feedback(
    body: FeedbackBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    clinic_id = current_user.get("clinic_id")

    feedback = Feedback(
        clinician_id=user_id,
        clinic_id=clinic_id,
        case_id=body.case_id,
        category=body.category,
        rating=body.rating,
        message=body.message,
        is_anonymous=body.is_anonymous,
        status=FeedbackStatus.pending,
    )
    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)

    return {
        "success": True,
        "data": {"id": str(feedback.id), "message": "Feedback submitted"},
    }


# ---------- Settings ----------

@router.get("/settings/profile")
async def get_profile(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        text("SELECT id, email, full_name, phone, status, last_login_at, created_at FROM users WHERE id = :uid"),
        {"uid": str(user_id)},
    )
    user = result.mappings().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "success": True,
        "data": {
            "id": str(user["id"]),
            "email": user["email"],
            "full_name": user["full_name"],
            "phone": user["phone"],
            "status": user["status"],
            "last_login_at": user["last_login_at"].isoformat() if user["last_login_at"] else None,
            "created_at": user["created_at"].isoformat() if user["created_at"] else None,
        },
    }


@router.patch("/settings/profile")
async def update_profile(
    body: ProfileUpdateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    updates = []
    params = {"uid": str(user_id), "now": datetime.now(timezone.utc)}

    if body.full_name is not None:
        updates.append("full_name = :full_name")
        params["full_name"] = body.full_name
    if body.phone is not None:
        updates.append("phone = :phone")
        params["phone"] = body.phone

    if not updates:
        return {"success": True, "data": {"message": "No changes"}}

    updates.append("updated_at = :now")
    sql = f"UPDATE users SET {', '.join(updates)} WHERE id = :uid"
    await db.execute(text(sql), params)
    await db.commit()

    return {"success": True, "data": {"message": "Profile updated"}}


@router.get("/settings/preferences")
async def get_preferences(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        return {"success": True, "data": {}}

    result = await db.execute(
        text("SELECT * FROM clinic_settings WHERE clinic_id = :cid"),
        {"cid": str(clinic_id)},
    )
    settings = result.mappings().first()
    if not settings:
        return {"success": True, "data": {}}

    return {
        "success": True,
        "data": {
            "model_confidence_threshold": settings.get("model_confidence_threshold"),
            "notification_preferences": settings.get("notification_preferences"),
            "branding": settings.get("branding"),
            "language": settings.get("language"),
            "timezone": settings.get("timezone"),
        },
    }


@router.patch("/settings/preferences")
async def update_preferences(
    body: PreferencesUpdateBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    clinic_id = current_user.get("clinic_id")
    if not clinic_id:
        raise HTTPException(status_code=400, detail="No clinic associated")

    updates = []
    params = {"cid": str(clinic_id), "now": datetime.now(timezone.utc)}
    update_data = body.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        col = field
        updates.append(f"{col} = :{col}")
        params[col] = value

    if not updates:
        return {"success": True, "data": {"message": "No changes"}}

    updates.append("updated_at = :now")
    sql = f"UPDATE clinic_settings SET {', '.join(updates)} WHERE clinic_id = :cid"
    await db.execute(text(sql), params)
    await db.commit()

    return {"success": True, "data": {"message": "Preferences updated"}}


@router.get("/settings/security")
async def get_security(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        text("SELECT mfa_enabled, last_login_at FROM users WHERE id = :uid"),
        {"uid": str(user_id)},
    )
    user = result.mappings().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "success": True,
        "data": {
            "mfa_enabled": user["mfa_enabled"],
            "last_login_at": user["last_login_at"].isoformat() if user["last_login_at"] else None,
        },
    }


@router.post("/settings/security/password")
async def change_password(
    body: PasswordChangeBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    result = await db.execute(
        text("SELECT password_hash FROM users WHERE id = :uid"),
        {"uid": str(user_id)},
    )
    user = result.mappings().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not bcrypt.checkpw(body.current_password.encode(), user["password_hash"].encode()):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    new_hash = bcrypt.hashpw(body.new_password.encode(), bcrypt.gensalt()).decode()
    await db.execute(
        text("UPDATE users SET password_hash = :hash, updated_at = :now WHERE id = :uid"),
        {"hash": new_hash, "now": datetime.now(timezone.utc), "uid": str(user_id)},
    )
    await db.commit()

    return {"success": True, "data": {"message": "Password changed"}}


@router.post("/settings/security/mfa/setup")
async def mfa_setup(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    secret = pyotp.random_base32()

    now = datetime.now(timezone.utc)
    device_id = str(uuid.uuid4())
    await db.execute(
        text(
            "INSERT INTO mfa_devices (id, user_id, totp_secret, is_verified, created_at, updated_at) "
            "VALUES (:id, :uid, :secret, false, :now, :now)"
        ),
        {"id": device_id, "uid": str(user_id), "secret": secret, "now": now},
    )
    await db.commit()

    otpauth_url = pyotp.totp.TOTP(secret).provisioning_uri(
        name=current_user.get("email", ""),
        issuer_name="DermaCare",
    )

    return {
        "success": True,
        "data": {"secret": secret, "otpauth_url": otpauth_url},
    }


@router.post("/settings/security/mfa/verify")
async def mfa_verify(
    body: MFAVerifyBody,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")

    result = await db.execute(
        text(
            "SELECT id, totp_secret FROM mfa_devices "
            "WHERE user_id = :uid AND is_verified = false ORDER BY created_at DESC LIMIT 1"
        ),
        {"uid": str(user_id)},
    )
    device = result.mappings().first()
    if not device:
        raise HTTPException(status_code=404, detail="No MFA device pending verification")

    totp = pyotp.TOTP(device["totp_secret"])
    if not totp.verify(body.code):
        raise HTTPException(status_code=400, detail="Invalid TOTP code")

    now = datetime.now(timezone.utc)
    await db.execute(
        text("UPDATE mfa_devices SET is_verified = true, updated_at = :now WHERE id = :did"),
        {"now": now, "did": str(device["id"])},
    )
    await db.execute(
        text("UPDATE users SET mfa_enabled = true, updated_at = :now WHERE id = :uid"),
        {"now": now, "uid": str(user_id)},
    )
    await db.commit()

    return {"success": True, "data": {"message": "MFA verified and enabled"}}


# ---------- Export ----------

@router.get("/history/export")
async def export_history(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_role("clinician")),
):
    user_id = current_user.get("user_id")
    clinic_id = current_user.get("clinic_id")

    export_case_history.delay(str(user_id), str(clinic_id))

    return {
        "success": True,
        "data": {"task_id": str(uuid.uuid4()), "status": "queued"},
    }
