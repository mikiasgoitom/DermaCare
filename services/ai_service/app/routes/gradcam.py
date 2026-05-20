from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request, Form
from typing import Optional

router = APIRouter(prefix="/api/v1/gradcam", tags=["gradcam"])


@router.post("/{case_id}")
async def generate_gradcam(
    case_id: str,
    request: Request,
    image: UploadFile = File(...),
    target_class: Optional[str] = Form(None),
):
    gradcam_analyzer = request.app.state.gradcam
    yolo = request.app.state.yolo_model

    if yolo.model is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Cannot generate Grad-CAM.",
        )

    image_bytes = await image.read()
    target = target_class or "unknown"

    result = gradcam_analyzer.generate(image_bytes, target, yolo.model)

    return {
        "success": True,
        "data": {
            "case_id": case_id,
            "heatmap_base64": result.heatmap_base64,
            "overlay_base64": result.overlay_base64,
            "target_class": result.target_class,
            "generated_at": result.generated_at,
        },
    }
