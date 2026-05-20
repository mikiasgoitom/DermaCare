from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np


@dataclass
class IQAResult:
    passed: bool
    score: float  # 0.0–1.0 composite
    rejection_reason: Optional[str]
    blur_score: float
    lighting_score: float
    is_properly_framed: bool


class ImageQualityAssessor:
    """Assess image quality for dermatological analysis."""

    def __init__(
        self,
        blur_threshold: float = 100.0,
        min_brightness: int = 30,
        max_brightness: int = 220,
        min_dimension: int = 224,
    ):
        self.blur_threshold = blur_threshold
        self.min_brightness = min_brightness
        self.max_brightness = max_brightness
        self.min_dimension = min_dimension

    def assess(self, image_bytes: bytes) -> IQAResult:
        """Assess image quality and return an IQAResult."""
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            return IQAResult(False, 0.0, "Could not decode image", 0, 0, False)

        blur = self._check_blur(img)
        lighting = self._check_lighting(img)
        framing = self._check_framing(img)

        rejection = None
        if blur < self.blur_threshold:
            rejection = f"Image too blurry (score={blur:.1f})"
        elif lighting["overexposed"]:
            rejection = "Image overexposed"
        elif lighting["underexposed"]:
            rejection = "Image underexposed"
        elif not framing["ok"]:
            rejection = f"Image too small (min {self.min_dimension}px)"

        # Composite score (0–1)
        blur_norm = min(blur / 500.0, 1.0)
        light_norm = 1.0 - abs(lighting["mean"] - 128) / 128
        score = round((blur_norm + light_norm) / 2, 3)

        return IQAResult(
            passed=rejection is None,
            score=score,
            rejection_reason=rejection,
            blur_score=round(blur, 2),
            lighting_score=round(lighting["mean"], 2),
            is_properly_framed=framing["ok"],
        )

    def _check_blur(self, img) -> float:
        """Calculate Laplacian variance as a blur metric."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return float(cv2.Laplacian(gray, cv2.CV_64F).var())

    def _check_lighting(self, img) -> dict:
        """Check mean brightness and exposure conditions."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        mean = float(gray.mean())
        return {
            "mean": mean,
            "overexposed": mean > self.max_brightness,
            "underexposed": mean < self.min_brightness,
        }

    def _check_framing(self, img) -> dict:
        """Check if image meets minimum dimension requirements."""
        h, w = img.shape[:2]
        return {
            "ok": w >= self.min_dimension and h >= self.min_dimension,
            "width": w,
            "height": h,
        }
