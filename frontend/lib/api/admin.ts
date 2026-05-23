import { apiFetch } from "./client";

export interface AccessRequest {
  id: string;
  user_id?: string;
  clinic_id?: string;
  license_number?: string | null;
  institution?: string | null;
  role_requested?: string | null;
  department?: string | null;
  document_path?: string | null;
  status?: string;
  created_at?: string;
}

export interface ClinicProfile {
  id: string;
  clinic_name?: string;
  display_name?: string;
  logo_url?: string | null;
  facility_type?: string | null;
  ownership_type?: string | null;
  year_established?: number | null;
  business_registration_number?: string | null;
  region?: string | null;
  city?: string | null;
  sub_city?: string | null;
  woreda?: string | null;
  kebele?: string | null;
  license_number?: string | null;
  license_issue_date?: string | null;
  license_expiry_date?: string | null;
  license_document_path?: string | null;
  status?: string;
  created_at?: string;
  updated_at?: string;
}

export interface ClinicMember {
  id: string;
  clinic_id: string;
  user_id: string;
  role?: string | null;
  department?: string | null;
  status?: string | null;
  invite_state?: string | null;
  joined_at?: string | null;
  created_at?: string;
  email?: string;
  full_name?: string;
  phone?: string;
}

export interface ClinicSettings {
  id: string;
  clinic_id: string;
  model_confidence_threshold?: number | null;
  notification_preferences?: Record<string, unknown> | null;
  branding?: Record<string, unknown> | null;
  language?: string | null;
  timezone?: string | null;
  updated_at?: string;
}

export interface DashboardSummary {
  total_cases: number;
  total_clinicians: number;
  avg_confidence: number;
  iqa_fail_rate: number;
  pending_reviews: number;
}

export interface ClinicAnalysis {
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
}

export interface SystemReport {
  total_cases: number;
  avg_confidence: number;
  top_conditions: Array<{ condition: string; count: number }>;
  total_clinics: number;
  total_users: number;
}

export interface PlatformIntelligenceReport {
  summary: {
    platform_analyses: number;
    active_clinics: number;
    total_clinics: number;
    avg_confidence: number;
    iqa_rejection_rate: number;
    flagged_cases: number;
    new_users_30d: number;
  };
  clinic_performance: Array<{
    id: string;
    name: string;
    plan: string;
    analyses: number;
    avg_confidence: number;
    iqa_reject_rate: number;
    flagged_cases: number;
    trend: "up" | "down" | "stable";
  }>;
  top_conditions: Array<{
    label: string;
    pct: number;
    color: string;
  }>;
  model_health: {
    version: string;
    status: string;
    map_score: number;
    precision: number;
    recall: number;
    f1_score: number;
    deployed_to_active_tenants: number;
  };
}

export interface PlatformSettings extends Record<string, unknown> {}
export interface SecuritySettings extends Record<string, unknown> {}
export interface ModelSettings extends Record<string, unknown> {}
export interface BillingSettings extends Record<string, unknown> {}
export interface NotificationSettings extends Record<string, unknown> {}
export interface AboutSettings {
  name: string;
  version: string;
  description: string;
  environment: string;
  api_version: string;
  license: string;
}

export interface SuperAdminFeedbackItem {
  id: string;
  category: string;
  rating: number;
  message: string;
  case_id?: string | null;
  is_anonymous: boolean;
  status?: string | null;
  admin_response?: string | null;
  clinician_name?: string | null;
  clinician_email?: string | null;
  clinic_name?: string | null;
  case_condition?: string | null;
  created_at: string;
}

type CreatedResponse = { message?: string };

// Clinic admin routes
export const getClinicProfile = (): Promise<ClinicProfile> => apiFetch("/admin/clinic/profile");
export const updateClinicProfile = (data: Partial<ClinicProfile>): Promise<CreatedResponse> =>
  apiFetch("/admin/clinic/profile", { method: "PATCH", body: JSON.stringify(data) });
export const uploadClinicLicense = (formData: FormData): Promise<CreatedResponse> =>
  apiFetch("/admin/clinic/license", { method: "POST", body: formData });
export const listClinicMembers = (params?: { role?: string; status?: string; search?: string; page?: number; limit?: number }): Promise<ClinicMember[]> => {
  const query = new URLSearchParams();
  if (params?.role) query.set("role", params.role);
  if (params?.status) query.set("status", params.status);
  if (params?.search) query.set("search", params.search);
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/admin/clinic/members${suffix ? `?${suffix}` : ""}`);
};
export const createClinicMember = (data: { email: string; full_name: string; role: string; department?: string | null }): Promise<{ member_id: string; user_id: string; invitation_token: string; message: string }> =>
  apiFetch("/admin/clinic/members", { method: "POST", body: JSON.stringify(data) });
export const getClinicMember = (id: string): Promise<ClinicMember> => apiFetch(`/admin/clinic/members/${id}`);
export const updateClinicMember = (id: string, data: Partial<ClinicMember>): Promise<CreatedResponse> =>
  apiFetch(`/admin/clinic/members/${id}`, { method: "PATCH", body: JSON.stringify(data) });
export const suspendClinicMember = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/admin/clinic/members/${id}/suspend`, { method: "POST" });
export const reactivateClinicMember = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/admin/clinic/members/${id}/reactivate`, { method: "POST" });
export const resendClinicMemberInvite = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/admin/clinic/members/${id}/resend-invite`, { method: "POST" });

export const listAccessRequests = (): Promise<AccessRequest[]> => apiFetch("/admin/clinic/access-requests");
export const approveAccessRequest = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/admin/clinic/access-requests/${id}/approve`, { method: "POST" });
export const rejectAccessRequest = (id: string, review_note?: string): Promise<CreatedResponse> =>
  apiFetch(`/admin/clinic/access-requests/${id}/reject`, {
    method: "POST",
    body: JSON.stringify({ review_note }),
  });

export const getClinicSettings = (): Promise<ClinicSettings> => apiFetch("/admin/clinic/settings");
export const updateClinicSettings = (data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch("/admin/clinic/settings", { method: "PATCH", body: JSON.stringify(data) });

export const getClinicDashboardSummary = (): Promise<DashboardSummary> => apiFetch("/admin/dashboard/summary");
export const listClinicAnalyses = (params?: { clinician_id?: string; condition?: string; status?: string; date_from?: string; date_to?: string; page?: number; limit?: number }): Promise<ClinicAnalysis[]> => {
  const query = new URLSearchParams();
  if (params?.clinician_id) query.set("clinician_id", params.clinician_id);
  if (params?.condition) query.set("condition", params.condition);
  if (params?.status) query.set("status", params.status);
  if (params?.date_from) query.set("date_from", params.date_from);
  if (params?.date_to) query.set("date_to", params.date_to);
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/admin/analyses${suffix ? `?${suffix}` : ""}`);
};
export const getClinicFairnessReport = (): Promise<Record<string, number>> => apiFetch("/admin/reports/fairness");
export const getClinicActivityReport = (params?: { page?: number; limit?: number }): Promise<ClinicAnalysis[]> => {
  const query = new URLSearchParams();
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/admin/reports/activity${suffix ? `?${suffix}` : ""}`);
};
export const exportClinicReport = (): Promise<{ task_id: string; status: string }> => apiFetch("/admin/reports/export");

// Super admin routes
export const getSuperAdminDashboardSummary = (): Promise<{ total_clinics: number; total_users: number; total_analyses: number; active_clinics: number; suspended_clinics: number; platform_uptime: string }> =>
  apiFetch("/super-admin/dashboard/summary");
export const listClinics = (params?: { status?: string; plan?: string; page?: number; limit?: number }): Promise<Array<Record<string, unknown>>> => {
  const query = new URLSearchParams();
  if (params?.status) query.set("status", params.status);
  if (params?.plan) query.set("plan", params.plan);
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/super-admin/clinics${suffix ? `?${suffix}` : ""}`);
};
export const getClinicById = (id: string): Promise<Record<string, unknown>> => apiFetch(`/super-admin/clinics/${id}`);
export const onboardNewClinic = (data: Record<string, unknown>): Promise<{ clinic_id: string; user_id: string; invitation_token: string; message: string }> =>
  apiFetch("/super-admin/clinics/onboard", { method: "POST", body: JSON.stringify(data) });
export const updateSuperAdminClinic = (id: string, data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch(`/super-admin/clinics/${id}`, { method: "PATCH", body: JSON.stringify(data) });
export const activateSuperAdminClinic = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/super-admin/clinics/${id}/activate`, { method: "POST" });
export const suspendSuperAdminClinic = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/super-admin/clinics/${id}/suspend`, { method: "POST" });
export const listClinicUsers = (id: string, params?: { page?: number; limit?: number }): Promise<Array<Record<string, unknown>>> => {
  const query = new URLSearchParams();
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/super-admin/clinics/${id}/users${suffix ? `?${suffix}` : ""}`);
};
export const listClinicUsage = (id: string, params?: { page?: number; limit?: number }): Promise<Array<Record<string, unknown>>> => {
  const query = new URLSearchParams();
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/super-admin/clinics/${id}/analyses${suffix ? `?${suffix}` : ""}`);
};

export const listAdmins = (params?: { page?: number; limit?: number }): Promise<Array<Record<string, unknown>>> => {
  const query = new URLSearchParams();
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/super-admin/admins${suffix ? `?${suffix}` : ""}`);
};
export const getAdmin = (id: string): Promise<Record<string, unknown>> => apiFetch(`/super-admin/admins/${id}`);
export const createAdmin = (data: { email: string; full_name: string; phone?: string }): Promise<{ user_id: string; invitation_token: string; message: string }> =>
  apiFetch("/super-admin/admins", { method: "POST", body: JSON.stringify(data) });
export const updateAdmin = (id: string, data: { full_name?: string; phone?: string }): Promise<CreatedResponse> =>
  apiFetch(`/super-admin/admins/${id}`, { method: "PATCH", body: JSON.stringify(data) });
export const deactivateAdmin = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/super-admin/admins/${id}/deactivate`, { method: "POST" });
export const resendAdminInvite = (id: string): Promise<CreatedResponse> =>
  apiFetch(`/super-admin/admins/${id}/resend-invite`, { method: "POST" });

export const getSystemReport = (): Promise<SystemReport> => apiFetch("/super-admin/reports/system");
export const getFairnessReport = (): Promise<Record<string, number>> => apiFetch("/super-admin/reports/fairness");
export const getPlatformIntelligenceReport = (): Promise<PlatformIntelligenceReport> =>
  apiFetch("/super-admin/reports/platform-intelligence");
export const getActivityLog = (params?: { page?: number; limit?: number }): Promise<Array<Record<string, unknown>>> => {
  const query = new URLSearchParams();
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/super-admin/activity${suffix ? `?${suffix}` : ""}`);
};

export const getPlatformSettings = (): Promise<PlatformSettings> => apiFetch("/super-admin/settings/platform");
export const updatePlatformSettings = (data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch("/super-admin/settings/platform", { method: "PATCH", body: JSON.stringify(data) });
export const getSecuritySettings = (): Promise<SecuritySettings> => apiFetch("/super-admin/settings/security");
export const updateSecuritySettings = (data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch("/super-admin/settings/security", { method: "PATCH", body: JSON.stringify(data) });
export const getModelSettings = (): Promise<ModelSettings> => apiFetch("/super-admin/settings/model");
export const updateModelSettings = (data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch("/super-admin/settings/model", { method: "PATCH", body: JSON.stringify(data) });
export const getBillingSettings = (): Promise<BillingSettings> => apiFetch("/super-admin/settings/billing");
export const updateBillingSettings = (data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch("/super-admin/settings/billing", { method: "PATCH", body: JSON.stringify(data) });
export const getNotificationSettings = (): Promise<NotificationSettings> => apiFetch("/super-admin/settings/notifications");
export const updateNotificationSettings = (data: Record<string, unknown>): Promise<CreatedResponse> =>
  apiFetch("/super-admin/settings/notifications", { method: "PATCH", body: JSON.stringify(data) });
export const getAboutSettings = (): Promise<AboutSettings> => apiFetch("/super-admin/settings/about");

export const getSuperAdminFeedbacks = (params?: {
  status?: string;
  category?: string;
  search?: string;
  page?: number;
  limit?: number;
}): Promise<SuperAdminFeedbackItem[]> => {
  const query = new URLSearchParams();
  if (params?.status) query.set("status", params.status);
  if (params?.category) query.set("category", params.category);
  if (params?.search) query.set("search", params.search);
  if (params?.page !== undefined) query.set("page", String(params.page));
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const suffix = query.toString();
  return apiFetch(`/super-admin/feedbacks${suffix ? `?${suffix}` : ""}`);
};
