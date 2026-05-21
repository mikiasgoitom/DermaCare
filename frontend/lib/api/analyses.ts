import { apiFetch, getAccessToken, API_BASE_URL } from "./client";

export interface AnalysisResult {
  id: string;
  condition: string;
  confidence: number;
  risk: "high" | "medium" | "low";
  date: string;
  status: string;
  clinician_id: string;
  clinic_id?: string;
  iqa_score?: number | null;
  iqa_passed?: boolean | null;
}

export interface AnalysisFilters {
  condition?: string;
  min_confidence?: number;
  date_from?: string;
  date_to?: string;
  status?: string;
  page?: number;
  limit?: number;
}

type BackendAnalysis = {
  id: string;
  clinic_id?: string;
  clinician_id?: string;
  status?: string;
  predicted_condition?: string | null;
  confidence_score?: number | null;
  risk_level?: string | null;
  iqa_score?: number | null;
  iqa_passed?: boolean | null;
  created_at?: string;
};

function mapAnalysis(result: BackendAnalysis): AnalysisResult {
  return {
    id: result.id,
    condition: result.predicted_condition ?? "Unknown",
    confidence: typeof result.confidence_score === "number" ? Math.round(result.confidence_score * 100) : 0,
    risk: (result.risk_level as AnalysisResult["risk"]) ?? "low",
    date: result.created_at ?? "",
    status: result.status ?? "unknown",
    clinician_id: result.clinician_id ?? "",
    clinic_id: result.clinic_id,
    iqa_score: result.iqa_score,
    iqa_passed: result.iqa_passed,
  };
}

export const getAnalyses = (filters?: AnalysisFilters): Promise<AnalysisResult[]> => {
  const params = new URLSearchParams();
  if (filters?.condition) params.set("condition", filters.condition);
  if (filters?.min_confidence !== undefined) params.set("min_confidence", String(filters.min_confidence));
  if (filters?.date_from) params.set("date_from", filters.date_from);
  if (filters?.date_to) params.set("date_to", filters.date_to);
  if (filters?.status) params.set("status", filters.status);
  if (filters?.page !== undefined) params.set("page", String(filters.page));
  if (filters?.limit !== undefined) params.set("limit", String(filters.limit));
  const query = params.toString();
  return apiFetch<BackendAnalysis[]>(`/clinician/analyses${query ? `?${query}` : ""}`).then((items) =>
    items.map(mapAnalysis)
  );
};

export const getAnalysis = (id: string): Promise<AnalysisResult> =>
  apiFetch<BackendAnalysis>(`/clinician/analyses/${id}`).then(mapAnalysis);

export const submitAnalysis = (formData: FormData): Promise<AnalysisResult> =>
  {
    const normalized = new FormData();
    for (const [key, value] of formData.entries()) {
      if (key === "file" && !normalized.has("image")) {
        normalized.append("image", value);
      } else {
        normalized.append(key, value);
      }
    }

    return apiFetch<BackendAnalysis | { id: string; status?: string; predicted_condition?: string | null; confidence_score?: number | null; risk_level?: string | null; iqa_score?: number | null; iqa_passed?: boolean | null }>("/clinician/analyses", {
      method: "POST",
      body: normalized,
    }).then((result) =>
      mapAnalysis({
        id: result.id,
        status: (result as BackendAnalysis).status,
        predicted_condition: (result as BackendAnalysis).predicted_condition,
        confidence_score: (result as BackendAnalysis).confidence_score,
        risk_level: (result as BackendAnalysis).risk_level,
        iqa_score: (result as BackendAnalysis).iqa_score,
        iqa_passed: (result as BackendAnalysis).iqa_passed,
      })
    );
  };

export const deleteAnalysis = (id: string): Promise<void> =>
  apiFetch(`/clinician/analyses/${id}`, { method: "DELETE" });

export const reviewAnalysis = (id: string, data: {
  status?: "reviewed" | "flagged" | "follow_up_required";
  clinical_notes?: string;
  secondary_review_requested?: boolean;
}): Promise<{ message: string }> =>
  apiFetch(`/clinician/analyses/${id}/review`, {
    method: "POST",
    body: JSON.stringify({
      status: data.status ?? "reviewed",
      clinical_notes: data.clinical_notes,
      secondary_review_requested: data.secondary_review_requested ?? false,
    }),
  });

export const downloadReport = async (id: string): Promise<Blob> => {
  const token = getAccessToken();
  const res = await fetch(
    `${API_BASE_URL}/clinician/analyses/${id}/report`,
    { headers: token ? { Authorization: `Bearer ${token}` } : {} }
  );
  if (!res.ok) throw new Error("Failed to download report");
  return res.blob();
};
