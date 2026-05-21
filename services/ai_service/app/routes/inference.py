from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from shared.db import get_db

INFERENCE_RESPONSE_EXAMPLE = {
    "iqa_passed": True,
    "iqa_score": 98.2,
    "iqa_rejection_reason": None,
    "predicted_condition": "eczema",
    "confidence_score": 0.93,
    "risk_level": "low",
    "predictions": [
        {
            "rank": 1,
            "class_id": 3,
            "class_name": "eczema",
            "confidence": 0.93,
            "bounding_box": [12, 24, 120, 160],
        }
    ],
}

router = APIRouter(
    prefix="/api/v1/inference",
    tags=["inference"],
    responses={
        200: {
            "content": {"application/json": {"example": INFERENCE_RESPONSE_EXAMPLE}}
        }
    },
)


@router.post("/predict")
async def predict(
    request: Request,
    image: UploadFile = File(...),
):
    iqa = request.app.state.iqa
    yolo = request.app.state.yolo_model

    image_bytes = await image.read()

    # Run IQA
    iqa_result = iqa.assess(image_bytes)

    if not iqa_result.passed:
        return {
            "iqa_passed": False,
            "iqa_score": iqa_result.score,
            "iqa_rejection_reason": iqa_result.rejection_reason,
            "predicted_condition": None,
            "confidence_score": None,
            "risk_level": None,
            "predictions": [],
        }

    # Check model loaded
    if yolo.model is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Place yolo26m.pt in the weights directory.",
        )

    # Run YOLO inference
    prediction_result = yolo.predict(image_bytes)

    predictions = [
        {
            "rank": p.rank,
            "class_id": p.class_id,
            "class_name": p.class_name,
            "confidence": p.confidence,
            "bounding_box": p.bounding_box,
        }
        for p in prediction_result.predictions
    ]

    return {
        "iqa_passed": True,
        "iqa_score": iqa_result.score,
        "iqa_rejection_reason": None,
        "predicted_condition": prediction_result.predicted_condition,
        "confidence_score": prediction_result.confidence_score,
        "risk_level": prediction_result.risk_level,
        "predictions": predictions,
    }


@router.get("/{case_id}/result")
async def get_result(
    case_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text(
            "SELECT id, case_id, class_id, class_name, confidence, bounding_box, rank, created_at "
            "FROM analysis_predictions WHERE case_id = :case_id ORDER BY rank"
        ),
        {"case_id": case_id},
    )
    rows = result.mappings().all()

    if not rows:
        raise HTTPException(status_code=404, detail="No predictions found for this case")

    predictions = [
        {
            "id": str(r["id"]),
            "case_id": str(r["case_id"]),
            "rank": r["rank"],
            "class_id": r["class_id"],
            "class_name": r["class_name"],
            "confidence": r["confidence"],
            "bounding_box": r["bounding_box"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]

    return {"success": True, "data": predictions}


@router.get("/health")
async def health(request: Request):
    yolo = request.app.state.yolo_model
    info = yolo.get_model_info()
    return {
        "model_loaded": info["model_loaded"],
        "device": info["device"],
        "model_version": info["model_version"],
        "status": "ok",
    }
