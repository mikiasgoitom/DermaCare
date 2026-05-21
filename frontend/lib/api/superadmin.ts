import { apiFetch } from "./client";

export interface SuperAdminAdmin {
  id: string;
  full_name: string;
  email: string;
  phone?: string;
  status?: string;
  created_at?: string;
}

type BackendAdmin = {
  id: string;
  email: string;
  full_name: string;
  phone?: string;
  status?: string;
  created_at?: string;
};

function mapAdmin(admin: BackendAdmin): SuperAdminAdmin {
  return {
    id: admin.id,
    full_name: admin.full_name,
    email: admin.email,
    phone: admin.phone,
    status: admin.status,
    created_at: admin.created_at,
  };
}

export const getSuperAdmins = (): Promise<SuperAdminAdmin[]> =>
  apiFetch<BackendAdmin[]>("/super-admin/admins").then((items) => items.map(mapAdmin));

export const createSuperAdmin = (payload: { full_name: string; email: string; phone?: string; clinic_id?: string; }) =>
  apiFetch<{
    user_id: string;
    invitation_token: string;
    message: string;
  }>("/super-admin/admins", { method: "POST", body: JSON.stringify(payload) }).then((result) => ({
    id: result.user_id,
    full_name: payload.full_name,
    email: payload.email,
    phone: payload.phone,
    status: "pending_activation",
    created_at: new Date().toISOString(),
  }));

export const deactivateSuperAdmin = (id: string) =>
  apiFetch(`/super-admin/admins/${id}/deactivate`, { method: "POST" });

export const resendSuperAdminInvite = (id: string) =>
  apiFetch(`/super-admin/admins/${id}/resend-invite`, { method: "POST" });
