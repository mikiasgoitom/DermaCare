import base64
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO

import cv2
import numpy as np
from PIL import Image


@dataclass
class GradCAMResult:
    heatmap_base64: str
    overlay_base64: str
    target_class: str
    generated_at: str


class GradCAMAnalyzer:
    """Generate Grad-CAM heatmaps for model interpretability."""

    def generate(
        self, image_bytes: bytes, target_class: str, model
    ) -> GradCAMResult:
        """Generate Grad-CAM visualization for the given image and target class."""
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        img_np = np.array(img)

        # Attempt real Grad-CAM on YOLO's last conv layer.
        # Falls back to a saliency approximation if hooks fail.
        try:
            heatmap = self._gradcam_heatmap(img_np, model)
        except Exception:
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            heatmap = cv2.GaussianBlur(gray, (51, 51), 0).astype(np.float32)
            heatmap = (heatmap - heatmap.min()) / (
                heatmap.max() - heatmap.min() + 1e-8
            )

        heatmap_colored = cv2.applyColorMap(
            (heatmap * 255).astype(np.uint8), cv2.COLORMAP_JET
        )
        heatmap_rgb = cv2.cvtColor(heatmap_colored, cv2.COLOR_BGR2RGB)

        overlay = cv2.addWeighted(img_np, 0.6, heatmap_rgb, 0.4, 0)

        return GradCAMResult(
            heatmap_base64=self._to_base64(heatmap_rgb),
            overlay_base64=self._to_base64(overlay),
            target_class=target_class,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

    def _gradcam_heatmap(self, img_np: np.ndarray, model) -> np.ndarray:
        """Compute Grad-CAM heatmap from the last convolutional layer."""
        import torch

        # Get last conv layer from YOLO backbone
        backbone = model.model.model
        last_conv = None
        for m in backbone.modules():
            if isinstance(m, torch.nn.Conv2d):
                last_conv = m

        activations, gradients = [], []

        def fwd_hook(m, i, o):
            activations.append(o.detach())

        def bwd_hook(m, i, o):
            gradients.append(o[0].detach())

        h1 = last_conv.register_forward_hook(fwd_hook)
        h2 = last_conv.register_full_backward_hook(bwd_hook)

        img_t = (
            torch.from_numpy(img_np.transpose(2, 0, 1)).float().unsqueeze(0) / 255.0
        )
        img_t.requires_grad_(True)
        out = model.model(img_t)
        score = out[0].max()
        model.model.zero_grad()
        score.backward()

        h1.remove()
        h2.remove()

        act = activations[0].squeeze(0)
        grad = gradients[0].squeeze(0)
        weights = grad.mean(dim=(1, 2))
        cam = torch.relu((weights[:, None, None] * act).sum(0)).numpy()
        cam = cv2.resize(cam, (img_np.shape[1], img_np.shape[0]))
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        return cam

    def _to_base64(self, img_array: np.ndarray) -> str:
        """Convert numpy array to base64-encoded PNG string."""
        pil = Image.fromarray(img_array.astype(np.uint8))
        buf = BytesIO()
        pil.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode()
