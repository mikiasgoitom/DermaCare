from __future__ import annotations

import importlib.util
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from PIL import Image


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "services"
    / "ai_service"
    / "app"
    / "ml"
    / "iqa.py"
)

spec = importlib.util.spec_from_file_location("dermacare_iqa", MODULE_PATH)
iqa_module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(iqa_module)

ImageQualityAssessor = iqa_module.ImageQualityAssessor


def image_bytes(
    *,
    size: tuple[int, int] = (256, 256),
    color: tuple[int, int, int] = (128, 128, 128),
    checkerboard: bool = False,
) -> bytes:
    if checkerboard:
        tile = np.indices(size).sum(axis=0) % 2
        arr = (tile * 255).astype(np.uint8)
        rgb = np.stack([arr, arr, arr], axis=-1)
        image = Image.fromarray(rgb, "RGB")
    else:
        image = Image.new("RGB", size, color)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_iqa_rejects_invalid_image_bytes() -> None:
    assessor = ImageQualityAssessor()

    result = assessor.assess(b"not an image")

    assert result.passed is False
    assert result.rejection_reason == "Could not decode image"


def test_iqa_rejects_small_images() -> None:
    assessor = ImageQualityAssessor(blur_threshold=0, min_dimension=224)

    result = assessor.assess(image_bytes(size=(64, 64), checkerboard=True))

    assert result.passed is False
    assert "too small" in result.rejection_reason.lower()
    assert result.is_properly_framed is False


@pytest.mark.parametrize(
    ("color", "expected_reason"),
    [
        ((255, 255, 255), "overexposed"),
        ((0, 0, 0), "underexposed"),
    ],
)
def test_iqa_rejects_bad_lighting(
    color: tuple[int, int, int], expected_reason: str
) -> None:
    assessor = ImageQualityAssessor(blur_threshold=0)

    result = assessor.assess(image_bytes(color=color))

    assert result.passed is False
    assert expected_reason in result.rejection_reason.lower()


def test_iqa_accepts_sharp_well_lit_image() -> None:
    assessor = ImageQualityAssessor(blur_threshold=0, min_dimension=224)

    result = assessor.assess(image_bytes(checkerboard=True))

    assert result.passed is True
    assert result.rejection_reason is None
    assert 0 <= result.score <= 1
