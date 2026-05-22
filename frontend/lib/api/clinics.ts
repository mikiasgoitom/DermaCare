import { apiFetch } from "./client";

export interface Clinic {
  id: string;
  name: string;
  display_name?: string;
  admin_email?: string;
  license_number?: string;
  department?: string;
  region?: string;
  city?: string;
  facility_type?: string;
  ownership_type?: string;
  status: "active" | "pending" | "suspended" | string;
  created_at: string;
}

export interface OnboardClinicPayload {
  clinic_name: string;
  display_name?: string;
  region?: string;
  city?: string;
  facility_type?: string;
  ownership_type?: string;
  admin_email: string;
  admin_full_name: string;
  license_number: string;
}

type BackendClinic = {
  id: string;
  clinic_name?: string;
  display_name?: string;
  license_number?: string;
  status?: string;
  region?: string;
  city?: string;
  facility_type?: string;
  ownership_type?: string;
  created_at?: string;
};

function mapClinic(clinic: BackendClinic): Clinic {
  return {
    id: clinic.id,
    name: clinic.clinic_name ?? clinic.display_name ?? "Unnamed Clinic",
    display_name: clinic.display_name,
    admin_email: "",
    license_number: clinic.license_number ?? "",
    department: "",
    region: clinic.region,
    city: clinic.city,
    facility_type: clinic.facility_type,
    ownership_type: clinic.ownership_type,
    status: clinic.status ?? "pending",
    created_at: clinic.created_at ?? "",
  };
}

export const getClinics = (): Promise<Clinic[]> =>
  apiFetch<BackendClinic[]>("/super-admin/clinics").then((items) => items.map(mapClinic));

export const getClinic = (id: string): Promise<Clinic> =>
  apiFetch<BackendClinic>(`/super-admin/clinics/${id}`).then(mapClinic);

export const onboardClinic = (data: OnboardClinicPayload): Promise<Clinic> => {
  return apiFetch<{
    clinic_id: string;
    user_id: string;
    invitation_token: string;
    message: string;
  }>("/super-admin/clinics/onboard", {
    method: "POST",
    body: JSON.stringify(data),
  }).then((result) => ({
    id: result.clinic_id,
    name: data.clinic_name,
    display_name: data.display_name ?? data.clinic_name,
    admin_email: data.admin_email,
    license_number: data.license_number,
    department: "",
    region: data.region,
    city: data.city,
    facility_type: data.facility_type,
    ownership_type: data.ownership_type,
    status: "pending",
    created_at: new Date().toISOString(),
  }));
};

export const updateClinic = (
  id: string,
  data: Partial<Clinic>
): Promise<Clinic> =>
  apiFetch<BackendClinic>(`/super-admin/clinics/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  }).then(mapClinic);

export const suspendClinic = (id: string): Promise<void> =>
  apiFetch(`/super-admin/clinics/${id}/suspend`, { method: "POST" });

export const activateClinic = (id: string): Promise<void> =>
  apiFetch(`/super-admin/clinics/${id}/activate`, { method: "POST" });
