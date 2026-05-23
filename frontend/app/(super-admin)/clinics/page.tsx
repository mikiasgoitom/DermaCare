"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  getClinics,
  onboardClinic,
  suspendClinic,
  activateClinic,
  type Clinic as ClinicType,
  type OnboardClinicPayload,
} from "@/lib/api/clinics";

type ClinicStatus = "active" | "pending_setup" | "pending" | "suspended";

interface Clinic {
  id: string;
  name: string;
  display_name?: string;
  region?: string;
  city?: string;
  facility_type?: string;
  ownership_type?: string;
  status: ClinicStatus;
  created_at: string;
}

const STATUS_STYLE: Record<ClinicStatus, string> = {
  active: "bg-teal-100 text-teal-700",
  pending_setup: "bg-amber-100 text-amber-700",
  pending: "bg-amber-100 text-amber-700",
  suspended: "bg-rose-100 text-rose-700",
};

const SearchIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} className="h-4 w-4 text-slate-400">
    <circle cx="11" cy="11" r="7" />
    <path d="M21 21l-4.35-4.35" strokeLinecap="round" />
  </svg>
);

const ChevronIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-3.5 w-3.5 text-slate-400">
    <polyline points="6 9 12 15 18 9" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const ExternalIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} className="h-3.5 w-3.5">
    <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
    <polyline points="15 3 21 3 21 9" />
    <line x1="10" y1="14" x2="21" y2="3" />
  </svg>
);

function normalizeClinic(clinic: ClinicType): Clinic {
  return {
    id: clinic.id,
    name: clinic.name,
    display_name: clinic.display_name,
    region: clinic.region,
    city: clinic.city,
    facility_type: clinic.facility_type,
    ownership_type: clinic.ownership_type,
    status: (clinic.status as ClinicStatus) || "pending",
    created_at: clinic.created_at,
  };
}

export default function ClinicsPage() {
  const [clinics, setClinics] = useState<Clinic[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatus] = useState<"all" | ClinicStatus>("all");
  const [showModal, setShowModal] = useState(false);
  const [toast, setToast] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formData, setFormData] = useState({
    fullName: "",
    adminEmail: "",
    clinicName: "",
    displayName: "",
    region: "",
    city: "",
    facilityType: "",
    ownershipType: "",
  });

  const showToast = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(""), 3000);
  };

  useEffect(() => {
    let isMounted = true;

    const loadClinics = async () => {
      setLoading(true);
      try {
        const data = await getClinics();
        if (isMounted) {
          setClinics((data || []).map(normalizeClinic));
        }
      } catch (err: any) {
        console.error(err);
        if (isMounted) {
          setError(err?.message || "Failed to load clinics");
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadClinics();

    return () => {
      isMounted = false;
    };
  }, []);

  const resetForm = () => {
    setFormData({
      fullName: "",
      adminEmail: "",
      clinicName: "",
      displayName: "",
      region: "",
      city: "",
      facilityType: "",
      ownershipType: "",
    });
  };

  const handleOnboard = async () => {
    if (
      !formData.fullName ||
      !formData.adminEmail ||
      !formData.clinicName ||
      !formData.displayName ||
      !formData.region ||
      !formData.city ||
      !formData.facilityType ||
      !formData.ownershipType
    ) {
      showToast("Please fill all required fields");
      return;
    }

    setSubmitting(true);

    try {
      const payload: OnboardClinicPayload = {
        clinic_name: formData.clinicName,
        display_name: formData.displayName,
        region: formData.region,
        city: formData.city,
        facility_type: formData.facilityType,
        ownership_type: formData.ownershipType,
        admin_email: formData.adminEmail,
        admin_full_name: formData.fullName,
        license_number: "HC-PENDING",
      };

      const newClinic = await onboardClinic(payload);
      setClinics((prev) => [...prev, normalizeClinic(newClinic)]);
      setShowModal(false);
      resetForm();
      showToast(`✓ Clinic "${formData.clinicName}" onboarded. Invitation email sent.`);
    } catch (err: any) {
      console.error(err);
      showToast(`Error: ${err?.message || "Failed to onboard clinic"}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSuspend = async (clinic: Clinic) => {
    try {
      await suspendClinic(clinic.id);
      setClinics((prev) => prev.map((item) => (item.id === clinic.id ? { ...item, status: "suspended" } : item)));
      showToast(`${clinic.name} suspended.`);
    } catch (err: any) {
      showToast(`Error: ${err?.message || "Failed to suspend clinic"}`);
    }
  };

  const handleActivate = async (clinic: Clinic) => {
    try {
      await activateClinic(clinic.id);
      setClinics((prev) => prev.map((item) => (item.id === clinic.id ? { ...item, status: "active" } : item)));
      showToast(`${clinic.name} activated.`);
    } catch (err: any) {
      showToast(`Error: ${err?.message || "Failed to activate clinic"}`);
    }
  };

  const filtered = clinics.filter((clinic) => {
    const haystack = [clinic.name, clinic.display_name, clinic.region, clinic.city, clinic.facility_type, clinic.ownership_type]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    const matchSearch = !search || haystack.includes(search.toLowerCase());
    const matchStatus = statusFilter === "all" || clinic.status === statusFilter;
    return matchSearch && matchStatus;
  });

  return (
    <div className="flex min-h-screen" style={{ fontFamily: "'DM Sans', system-ui, sans-serif", background: "#f4f7fb" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');
        .row-hover:hover { background: #f8fafd; }
        @keyframes fadeUp { from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)} }
        .fade-in { animation: fadeUp 0.45s ease both; }
        @keyframes toastIn { from{transform:translateY(20px);opacity:0}to{transform:translateY(0);opacity:1} }
        .toast-anim { animation: toastIn 0.3s ease; }
        @keyframes modalIn { from{opacity:0;transform:scale(0.96)}to{opacity:1;transform:scale(1)} }
        .modal-in { animation: modalIn 0.25s ease; }
      `}</style>

      <div className="flex min-h-screen flex-1 flex-col overflow-hidden">
        <main className="fade-in flex-1 space-y-5 overflow-auto px-8 py-7">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-2xl font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
                Clinic Management
              </h1>
              <p className="mt-0.5 text-sm text-slate-400">
                Onboard, manage, and monitor all registered clinics on the platform.
              </p>
            </div>

            <button
              onClick={() => setShowModal(true)}
              disabled={loading}
              className="flex items-center gap-2 rounded-xl bg-blue-900 px-5 py-2.5 text-sm font-bold text-white shadow-lg transition-all hover:bg-blue-800 active:scale-95 disabled:opacity-50"
              style={{ fontFamily: "'Space Grotesk', sans-serif" }}
            >
              + Onboard New Clinic
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-4">
            <div className="flex items-center gap-4 rounded-xl border-l-4 border-l-violet-600 bg-white p-4 shadow-sm">
              {/* <div className="flex h-10 w-10 items-center justify-center rounded-full bg-violet-50 text-violet-600">📊</div> */}
              <div>
                <p className="text-xs uppercase tracking-widest text-slate-400">Total</p>
                <p className="text-2xl font-bold text-slate-800">{clinics.length}</p>
              </div>
            </div>

            <div className="flex items-center gap-4 rounded-xl border-l-4 border-l-teal-600 bg-white p-4 shadow-sm">
              {/* <div className="flex h-10 w-10 items-center justify-center rounded-full bg-emerald-50 text-teal-600">✅</div> */}
              <div>
                <p className="text-xs uppercase tracking-widest text-slate-400">Active</p>
                <p className="text-2xl font-bold text-slate-800">{clinics.filter((clinic) => clinic.status === "active").length}</p>
              </div>
            </div>

            <div className="flex items-center gap-4 rounded-xl border-l-4 border-l-amber-600 bg-white p-4 shadow-sm">
              {/* <div className="flex h-10 w-10 items-center justify-center rounded-full bg-amber-50 text-amber-600">⏳</div> */}
              <div>
                <p className="text-xs uppercase tracking-widest text-slate-400">Pending</p>
                <p className="text-2xl font-bold text-slate-800">{clinics.filter((clinic) => clinic.status === "pending" || clinic.status === "pending_setup").length}</p>
              </div>
            </div>

            <div className="flex items-center gap-4 rounded-xl border-l-4 border-l-rose-500 bg-white p-4 shadow-sm">
              {/* <div className="flex h-10 w-10 items-center justify-center rounded-full bg-rose-50 text-rose-500">🚫</div> */}
              <div>
                <p className="text-xs uppercase tracking-widest text-slate-400">Suspended</p>
                <p className="text-2xl font-bold text-slate-800">{clinics.filter((clinic) => clinic.status === "suspended").length}</p>
              </div>
            </div>
          </div>

          {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

          {loading ? (
            <div className="rounded-xl bg-white p-8 text-center text-slate-500 shadow-sm">Loading clinics...</div>
          ) : (
            <>
              <div className="flex flex-wrap items-end gap-4 rounded-xl bg-white px-5 py-4 shadow-sm">
                <div className="relative min-w-[200px] flex-1">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2"><SearchIcon /></span>
                  <input
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Search clinic, display name, region, or city…"
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2.5 pl-9 pr-4 text-sm text-slate-600 transition-all placeholder:text-slate-300 focus:outline-none focus:ring-2 focus:ring-violet-100"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-[9px] font-bold uppercase tracking-widest text-slate-400">Status</label>
                  <div className="relative">
                    <select
                      value={statusFilter}
                      onChange={(event) => setStatus(event.target.value as "all" | ClinicStatus)}
                      className="appearance-none rounded-lg border border-slate-200 bg-slate-50 py-2.5 pl-3 pr-8 text-sm text-slate-600 focus:outline-none"
                    >
                      <option value="all">All Status</option>
                      <option value="active">Active</option>
                      <option value="pending">Pending</option>
                      <option value="pending_setup">Pending Setup</option>
                      <option value="suspended">Suspended</option>
                    </select>
                    <span className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2"><ChevronIcon /></span>
                  </div>
                </div>

                <div className="ml-auto text-xs text-slate-400">
                  <span className="font-bold text-slate-600">{filtered.length}</span> of <span className="font-bold text-slate-600">{clinics.length}</span> clinics
                </div>
              </div>

              <div className="overflow-hidden rounded-xl bg-white shadow-sm">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 bg-[#fafbfc]">
                      {["Clinic", "Display Name", "Region", "City", "Status", "Actions"].map((heading) => (
                        <th key={heading} className="px-5 py-3.5 text-left text-[10px] font-semibold uppercase tracking-widest text-slate-400">
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-50">
                    {filtered.map((clinic) => (
                      <tr key={clinic.id} className="row-hover group transition-colors">
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-2.5">
                            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-indigo-600 text-[10px] font-bold text-white">
                              {clinic.name
                                .split(" ")
                                .map((word) => word[0])
                                .join("")
                                .slice(0, 2)}
                            </div>
                            <div>
                              <p className="text-xs font-bold text-slate-700">{clinic.name}</p>
                              <p className="text-[10px] font-mono text-slate-400">
                                {[clinic.facility_type, clinic.ownership_type].filter(Boolean).join(" • ") || "Facility details not set"}
                              </p>
                            </div>
                          </div>
                        </td>

                        <td className="px-5 py-4 text-xs font-semibold text-slate-600">{clinic.display_name || clinic.name}</td>
                        <td className="px-5 py-4 text-xs text-slate-600">{clinic.region || "-"}</td>
                        <td className="px-5 py-4 text-xs text-slate-600">{clinic.city || "-"}</td>
                        <td className="px-5 py-4">
                          <span className={`rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-widest ${STATUS_STYLE[clinic.status]}`}>
                            {clinic.status}
                          </span>
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-1.5">
                            <Link
                              href={`/super-admin/clinics/${clinic.id}`}
                              className="flex items-center gap-1 rounded-lg border border-violet-200 px-2.5 py-1 text-[11px] font-semibold text-violet-600 transition-colors hover:bg-violet-50"
                            >
                              <ExternalIcon />
                              View
                            </Link>

                            {clinic.status === "active" ? (
                              <button
                                onClick={() => handleSuspend(clinic)}
                                className="rounded-lg border border-rose-200 px-2.5 py-1 text-[11px] font-semibold text-rose-500 transition-colors hover:bg-rose-50"
                              >
                                Suspend
                              </button>
                            ) : (
                              <button
                                onClick={() => handleActivate(clinic)}
                                className="rounded-lg border border-teal-200 px-2.5 py-1 text-[11px] font-semibold text-teal-600 transition-colors hover:bg-teal-50"
                              >
                                Activate
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                <div className="flex items-center justify-between border-t border-slate-100 bg-[#fafbfc] px-5 py-3.5">
                  <p className="text-[11px] text-slate-400">
                    Showing <span className="font-bold text-slate-600">{filtered.length}</span> clinics
                  </p>
                </div>
              </div>
            </>
          )}
        </main>
      </div>

      {showModal && (
        <>
          <div className="fixed inset-0 z-40" style={{ background: "rgba(0,0,0,0.3)", backdropFilter: "blur(2px)" }} onClick={() => setShowModal(false)} />
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <div className="modal-in w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl">
              <div className="border-b border-slate-100 px-7 py-5" style={{ background: "linear-gradient(135deg, #0a0f1e, #1a0d35)" }}>
                <h2 className="text-lg font-bold text-white" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>Onboard New Clinic</h2>
                <p className="mt-0.5 text-[10px] uppercase tracking-widest text-violet-400/60">Creates a clinic admin account and sends an invitation</p>
              </div>

              <div className="space-y-4 px-7 py-6">
                {[
                  ["Clinic Name", "clinicName", "Memorial Health Systems"],
                  ["Display Name", "displayName", "Memorial"],
                  ["Region", "region", "Addis Ababa"],
                  ["City", "city", "Addis Ababa"],
                  ["Facility Type", "facilityType", "Hospital"],
                  ["Ownership Type", "ownershipType", "Private"],
                  ["Admin Full Name", "fullName", "Dr. Jane Doe"],
                  ["Admin Email", "adminEmail", "admin@clinic.org"],
                ].map(([label, key, placeholder]) => (
                  <div key={key}>
                    <label className="mb-1.5 block text-[10px] font-bold uppercase tracking-widest text-slate-400">{label}</label>
                    <input
                      placeholder={placeholder}
                      value={formData[key as keyof typeof formData]}
                      onChange={(event) => setFormData({ ...formData, [key]: event.target.value })}
                      disabled={submitting}
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700 placeholder:text-slate-300 transition-all focus:border-violet-400 focus:outline-none focus:ring-2 focus:ring-violet-100 disabled:opacity-50"
                    />
                  </div>
                ))}
              </div>

              <div className="space-y-2.5 px-7 pb-6">
                <button
                  onClick={handleOnboard}
                  disabled={submitting}
                  className="w-full rounded-xl bg-blue-900 py-3.5 text-sm font-bold text-white shadow-lg transition-all hover:bg-blue-800 active:scale-[0.98] disabled:opacity-50"
                  style={{ fontFamily: "'Space Grotesk', sans-serif" }}
                >
                  {submitting ? "Creating..." : "Create Clinic & Send Invitation"}
                </button>
                <button
                  onClick={() => setShowModal(false)}
                  disabled={submitting}
                  className="w-full py-2.5 text-[11px] font-bold uppercase tracking-widest text-slate-400 transition-colors hover:text-slate-600 disabled:opacity-50"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </>
      )}

      {toast && (
        <div className="toast-anim fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 items-center gap-3 rounded-xl px-5 py-3.5 text-sm font-semibold text-white shadow-xl" style={{ background: "linear-gradient(135deg, #0a0f1e, #7c3aed)" }}>
          {toast}
        </div>
      )}
    </div>
  );
}
