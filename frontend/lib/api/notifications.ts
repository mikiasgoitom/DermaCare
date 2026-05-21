import { apiFetch } from "./client";

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  type: string;
  is_read: boolean;
  entity_type?: string | null;
  entity_id?: string | null;
  created_at: string;
}

export interface NotificationListResponse {
  data: NotificationItem[];
  meta?: {
    page: number;
    limit: number;
    total: number;
  };
}

export const getNotifications = (params?: {
  is_read?: boolean;
  page?: number;
  limit?: number;
}): Promise<NotificationItem[]> => {
  const searchParams = new URLSearchParams();
  if (params?.is_read !== undefined) searchParams.set("is_read", String(params.is_read));
  if (params?.page !== undefined) searchParams.set("page", String(params.page));
  if (params?.limit !== undefined) searchParams.set("limit", String(params.limit));

  const query = searchParams.toString();
  return apiFetch<NotificationItem[]>(`/notifications${query ? `?${query}` : ""}`);
};

export const markNotificationRead = (id: string): Promise<{ message: string }> =>
  apiFetch(`/notifications/${id}/read`, { method: "POST" });
