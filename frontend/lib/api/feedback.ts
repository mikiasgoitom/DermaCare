import { apiFetch } from "./client";

export interface FeedbackItem {
  id: string;
  category: string;
  rating: number;
  message: string;
  case_id?: string | null;
  is_anonymous: boolean;
  status?: string | null;
  admin_response?: string | null;
  created_at: string;
}

export interface FeedbackCreate {
  category: string;
  rating: number;
  message: string;
  case_id?: string;
  is_anonymous?: boolean;
}

export const submitFeedback = (data: FeedbackCreate): Promise<{ id: string; message: string }> =>
  apiFetch("/clinician/feedback", { method: "POST", body: JSON.stringify(data) });

export const getFeedback = (): Promise<FeedbackItem[]> =>
  apiFetch("/clinician/feedback");
