"use client";

import { useEffect, useState } from "react";
import { Loader2, Plus } from "lucide-react";
import { getSuperAdminDashboardSummary, listClinics, getActivityLog } from "@/lib/api/admin";

export default function SuperAdminDashboard() {
  const [summary, setSummary] = useState<Awaited<ReturnType<typeof getSuperAdminDashboardSummary>> | null>(null);
  const [clinics, setClinics] = useState<Array<Record<string, unknown>>>([]);
  const [activity, setActivity] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);

  const stats: Array<[string, number | string]> = summary
    ? [
        ["Active Clinics", summary.active_clinics],
        ["Suspended Clinics", summary.suspended_clinics],
        ["Total Analyses", summary.total_analyses],
        ["Total Users", summary.total_users],
      ]
    : [
        ["Active Clinics", "—"],
        ["Suspended Clinics", "—"],
        ["Total Analyses", "—"],
        ["Total Users", "—"],
      ];

  useEffect(() => {
    const load = async () => {
      try {
        const [summaryData, clinicData, activityData] = await Promise.all([
          getSuperAdminDashboardSummary(),
          listClinics({ page: 1, limit: 6 }),
          getActivityLog({ page: 1, limit: 6 }),
        ]);
        setSummary(summaryData);
        setClinics(clinicData);
        setActivity(activityData);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  return (
    <div className="flex min-h-screen" style={{ fontFamily: "'DM Sans', system-ui, sans-serif", background: "#f4f7fb" }}>
      <main className="flex-1 px-8 py-7 overflow-auto space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
              Platform Overview
            </h1>
            <p className="text-sm text-slate-400 mt-0.5">Real-time visibility across all clinics and tenants.</p>
          </div>
          <button className="flex items-center gap-2 text-sm font-bold px-5 py-2.5 rounded-xl text-white bg-blue-900 hover:bg-blue-800 shadow-lg transition-all active:scale-95" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
            <Plus className="h-4 w-4" /> Onboard New Clinic
          </button>
        </div>

        <div className="grid grid-cols-4 gap-4">
          {stats.map((item, index) => (
            <div key={index} className="bg-white rounded-xl p-5 shadow-sm border-l-4" style={{ borderLeftColor: "#0d2444" }}>
              {loading ? (
                <div className="flex items-center justify-center py-6"><Loader2 className="h-5 w-5 animate-spin text-blue-600" /></div>
              ) : (
                <>
                  <p className="text-[11px] text-gray-400 uppercase tracking-widest font-medium">{item[0]}</p>
                  <p className="text-2xl font-bold text-[#0f2744] mt-0.5">{String(item[1])}</p>
                </>
              )}
            </div>
          ))}
        </div>

        <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
          <div className="bg-white rounded-xl shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#0f2744] uppercase tracking-widest">Clinics</h2>
              <span className="text-xs text-gray-400">Live from backend</span>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 text-[10px] uppercase tracking-widest text-gray-400 font-semibold">
                  {["Clinic", "Status", "Region", "City"].map((h) => (
                    <th key={h} className="px-6 py-3 text-left">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {clinics.map((clinic) => (
                  <tr key={String(clinic.id ?? clinic.clinic_name)} className="hover:bg-[#f8fafd] transition-colors">
                    <td className="px-6 py-4 font-semibold text-slate-700">{String(clinic.clinic_name ?? clinic.name ?? "Clinic")}</td>
                    <td className="px-6 py-4 text-sm text-slate-600">{String(clinic.status ?? "pending")}</td>
                    <td className="px-6 py-4 text-sm text-slate-600">{String(clinic.region ?? "—")}</td>
                    <td className="px-6 py-4 text-sm text-slate-600">{String(clinic.city ?? "—")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="bg-white rounded-xl shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#0f2744] uppercase tracking-widest">Recent Activity</h2>
              <span className="text-xs text-gray-400">{activity.length} events</span>
            </div>
            <div className="divide-y divide-gray-50">
              {activity.map((entry) => (
                <div key={String(entry.id)} className="px-6 py-4">
                  <p className="text-sm font-semibold text-slate-700">{String(entry.action ?? "Activity")}</p>
                  <p className="text-xs text-slate-400 mt-0.5">{String(entry.resource_type ?? "system")} {entry.resource_id ? `• ${String(entry.resource_id)}` : ""}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
