import { apiFetch } from "./client";

export interface Clinician {
  id: string;
  full_name: string;
  email: string;
  role: string;
  department: string;
  status: "active" | "pending" | "inactive" | "suspended" | string;
  created_at: string;
  user_id?: string;
  invite_state?: string;
}

export interface InviteClinicianPayload {
  email: string;
  full_name: string;
  role: string;
  department: string;
}

type BackendMember = {
  id: string;
  user_id?: string;
  full_name?: string;
  email?: string;
  role?: string;
  department?: string;
  status?: string;
  invite_state?: string;
  created_at?: string;
};

function mapClinician(member: BackendMember): Clinician {
  return {
    id: member.id,
    user_id: member.user_id,
    full_name: member.full_name ?? "",
    email: member.email ?? "",
    role: member.role ?? "",
    department: member.department ?? "",
    status: member.status ?? "pending",
    invite_state: member.invite_state,
    created_at: member.created_at ?? "",
  };
}

export const getClinicians = (): Promise<Clinician[]> =>
  apiFetch<BackendMember[]>("/admin/clinic/members").then((items) => items.map(mapClinician));

export const getClinician = (id: string): Promise<Clinician> =>
  apiFetch<BackendMember>(`/admin/clinic/members/${id}`).then(mapClinician);

export const inviteClinician = (data: InviteClinicianPayload): Promise<void> =>
  apiFetch("/admin/clinic/members", {
    method: "POST",
    body: JSON.stringify(data),
  });

export const updateClinician = (
  id: string,
  data: Partial<Clinician>
): Promise<Clinician> =>
  apiFetch<BackendMember>(`/admin/clinic/members/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  }).then(mapClinician);

export const deactivateClinician = (id: string): Promise<void> =>
  apiFetch(`/admin/clinic/members/${id}/suspend`, { method: "POST" });

export const reactivateClinician = (id: string): Promise<void> =>
  apiFetch(`/admin/clinic/members/${id}/reactivate`, { method: "POST" });

export const resendInvite = (id: string): Promise<void> =>
  apiFetch(`/admin/clinic/members/${id}/resend-invite`, { method: "POST" });

export const getAccessRequests = (): Promise<unknown[]> =>
  apiFetch("/admin/clinic/access-requests");

export const approveAccessRequest = (id: string): Promise<void> =>
  apiFetch(`/admin/clinic/access-requests/${id}/approve`, { method: "POST" });

export const rejectAccessRequest = (id: string, review_note?: string): Promise<void> =>
  apiFetch(`/admin/clinic/access-requests/${id}/reject`, {
    method: "POST",
    body: JSON.stringify({ review_note }),
  });
