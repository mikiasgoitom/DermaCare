import { apiFetch } from "./client";

export interface InferencePrediction {
  rank: number;
  class_id: number;
  class_name: string;
  confidence: number;
  bounding_box: number[];
}

export interface InferenceResult {
  iqa_passed: boolean;
  iqa_score: number | null;
  iqa_rejection_reason?: string | null;
  predicted_condition?: string | null;
  confidence_score?: number | null;
  risk_level?: string | null;
  predictions: InferencePrediction[];
}

export interface GradcamResult {
  case_id: string;
  heatmap_base64: string;
  overlay_base64: string;
  target_class: string;
  generated_at: string;
}

export const getInferenceHealth = (): Promise<{ model_loaded: boolean; device: string; model_version: string; status: string }> =>
  apiFetch("/api/v1/inference/health");

export const predictImage = (image: File): Promise<InferenceResult> => {
  const form = new FormData();
  form.append("image", image);
  return apiFetch("/api/v1/inference/predict", {
    method: "POST",
    body: form,
  });
};

export const getCaseInferenceResult = (caseId: string): Promise<InferencePrediction[]> =>
  apiFetch(`/api/v1/inference/${caseId}/result`);

export const generateGradcam = (caseId: string, image: File, targetClass?: string): Promise<GradcamResult> => {
  const form = new FormData();
  form.append("image", image);
  if (targetClass) form.append("target_class", targetClass);

  return apiFetch(`/api/v1/gradcam/${caseId}`, {
    method: "POST",
    body: form,
  });
};
