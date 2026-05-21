from dataclasses import dataclass, field
from typing import List, Optional
from io import BytesIO

from PIL import Image


@dataclass
class PredictionItem:
    rank: int
    class_id: int
    class_name: str
    confidence: float
    bounding_box: Optional[dict]


@dataclass
class YOLOPredictionResult:
    predicted_condition: str
    confidence_score: float
    risk_level: str
    predictions: List[PredictionItem]
    raw_output: dict = field(default_factory=dict)


class YOLOClassifier:
    """Singleton YOLO classifier loader. Loaded once at startup via lifespan."""

    _instance = None
    model = None
    device = "cpu"

    @classmethod
    def get(cls) -> "YOLOClassifier":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_model(self, weights_path: str) -> None:
        """Load YOLO classification weights from disk."""
        from ultralytics import YOLO
        import torch

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = YOLO(weights_path)
        self.model.to(self.device)

    def predict(self, image_bytes: bytes) -> YOLOPredictionResult:
        """Run inference on image bytes and return structured predictions."""
        if self.model is None:
            raise RuntimeError("Model not loaded")

        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        results = self.model(img, verbose=False)
        r = results[0]

        preds: List[PredictionItem] = []
        names = r.names if hasattr(r, "names") else {}
        probs = r.probs  # classification mode

        if probs is not None:
            top5_idx = probs.top5
            top5_conf = probs.top5conf.tolist()
            for rank, (idx, conf) in enumerate(zip(top5_idx, top5_conf), 1):
                preds.append(
                    PredictionItem(
                        rank=rank,
                        class_id=int(idx),
                        class_name=names.get(int(idx), str(idx)),
                        confidence=round(float(conf), 4),
                        bounding_box=None,
                    )
                )
        else:
            # Detection mode — use boxes if the model is not in classification mode
            boxes = r.boxes
            for rank, box in enumerate(
                sorted(boxes, key=lambda b: b.conf, reverse=True)[:5], 1
            ):
                idx = int(box.cls)
                conf = float(box.conf)
                xyxy = box.xyxy[0].tolist()
                preds.append(
                    PredictionItem(
                        rank=rank,
                        class_id=idx,
                        class_name=names.get(idx, str(idx)),
                        confidence=round(conf, 4),
                        bounding_box={
                            "x1": xyxy[0],
                            "y1": xyxy[1],
                            "x2": xyxy[2],
                            "y2": xyxy[3],
                        },
                    )
                )

        top = preds[0] if preds else PredictionItem(1, 0, "unknown", 0.0, None)
        conf = top.confidence
        risk = (
            "low"
            if conf >= 0.85
            else "medium"
            if conf >= 0.65
            else "high"
            if conf >= 0.45
            else "critical"
        )

        return YOLOPredictionResult(
            predicted_condition=top.class_name,
            confidence_score=conf,
            risk_level=risk,
            predictions=preds,
            raw_output={},
        )

    def get_model_info(self) -> dict:
        """Return model status information."""
        return {
            "model_loaded": self.model is not None,
            "device": self.device,
            "model_version": "yolo_inference",
        }