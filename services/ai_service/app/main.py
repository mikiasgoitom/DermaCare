import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.ml.yolo_inference import YOLOClassifier
from app.ml.iqa import ImageQualityAssessor
from app.ml.gradcam import GradCAMAnalyzer
from app.routes import inference, gradcam


@asynccontextmanager
async def lifespan(app: FastAPI):
    weights = os.getenv("YOLO_WEIGHTS_PATH", "/app/app/ml/weights/yolo26m.pt")
    yolo = YOLOClassifier.get()
    if os.path.exists(weights):
        yolo.load_model(weights)
    app.state.yolo_model = yolo
    app.state.iqa = ImageQualityAssessor(
        blur_threshold=float(os.getenv("IQA_BLUR_THRESHOLD", 100)),
        min_brightness=int(os.getenv("IQA_MIN_BRIGHTNESS", 30)),
        max_brightness=int(os.getenv("IQA_MAX_BRIGHTNESS", 220)),
        min_dimension=int(os.getenv("IQA_MIN_DIMENSION", 224)),
    )
    app.state.gradcam = GradCAMAnalyzer()
    yield


app = FastAPI(lifespan=lifespan, title="DermaCare AI Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inference.router)
app.include_router(gradcam.router)


@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": {"code": "INTERNAL", "message": str(exc)}},
    )
