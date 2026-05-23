"use client";

import { useEffect, useMemo, useState } from "react";
import { Loader2, Search, Star, MessageSquare, Filter } from "lucide-react";
import { getSuperAdminFeedbacks, type SuperAdminFeedbackItem } from "@/lib/api/admin";

const STATUS_OPTIONS = ["all", "pending", "reviewed", "resolved"] as const;
const CATEGORY_OPTIONS = ["all", "AI Diagnosis Accuracy", "UI / User Experience", "Image Upload & Processing", "Report Generation", "System Performance", "Other"] as const;

function statusStyle(status?: string | null) {
  switch ((status || "pending").toLowerCase()) {
    case "reviewed":
      return "bg-blue-100 text-blue-700";
    case "resolved":
      return "bg-emerald-100 text-emerald-700";
    default:
      return "bg-amber-100 text-amber-700";
  }
}

function categoryBadge(category: string) {
  if (category === "AI Diagnosis Accuracy") return "bg-violet-100 text-violet-700";
  if (category === "UI / User Experience") return "bg-sky-100 text-sky-700";
  if (category === "Image Upload & Processing") return "bg-teal-100 text-teal-700";
  if (category === "Report Generation") return "bg-indigo-100 text-indigo-700";
  if (category === "System Performance") return "bg-rose-100 text-rose-700";
  return "bg-slate-100 text-slate-600";
}

export default function SuperAdminFeedbacksPage() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<(typeof STATUS_OPTIONS)[number]>("all");
  const [category, setCategory] = useState<(typeof CATEGORY_OPTIONS)[number]>("all");
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState<SuperAdminFeedbackItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await getSuperAdminFeedbacks({
          status: status === "all" ? undefined : status,
          category: category === "all" ? undefined : category,
          search: search || undefined,
          page: 1,
          limit: 100,
        });
        if (mounted) setItems(data);
      } catch (err) {
        if (mounted) {
          setError(err instanceof Error ? err.message : "Failed to load feedback");
        }
      } finally {
        if (mounted) setLoading(false);
      }
    };

    void load();

    return () => {
      mounted = false;
    };
  }, [search, status, category]);

  const stats = useMemo(() => {
    const total = items.length;
    const pending = items.filter((item) => (item.status || "pending") === "pending").length;
    const reviewed = items.filter((item) => (item.status || "pending") === "reviewed").length;
    const resolved = items.filter((item) => (item.status || "pending") === "resolved").length;
    return { total, pending, reviewed, resolved };
  }, [items]);

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-[var(--color-surface)]" style={{ fontFamily: "'DM Sans', system-ui, sans-serif" }}>
      <main className="flex-1 px-8 py-7 overflow-auto space-y-6">
        <div className="flex items-start justify-between fade-in">
          <div>
            <h1 className="text-2xl font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
              Feedback Center
            </h1>
            <p className="text-sm text-slate-400 mt-0.5">Review clinician feedback across the platform.</p>
          </div>
        </div>

        <div className="grid grid-cols-4 gap-4">
          {[
            ["Total", stats.total],
            ["Pending", stats.pending],
            ["Reviewed", stats.reviewed],
            ["Resolved", stats.resolved],
          ].map(([label, value]) => (
            <div key={String(label)} className="bg-white rounded-xl p-5 shadow-sm border-l-4" style={{ borderLeftColor: "#0d2444" }}>
              <p className="text-[10px] uppercase tracking-widest font-semibold text-slate-400">{label}</p>
              <p className="text-2xl font-bold text-slate-800 mt-1" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>{String(value)}</p>
            </div>
          ))}
        </div>

        <div className="bg-white rounded-xl shadow-sm px-5 py-4 flex items-center gap-4">
          <div className="relative flex-1 max-w-md">
            <span className="absolute left-3 top-1/2 -translate-y-1/2"><Search className="w-4 h-4 text-slate-400" /></span>
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search feedback, clinician, or clinic..."
              className="w-full pl-9 pr-4 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-slate-200 text-slate-600 placeholder:text-slate-300 transition-all"
            />
          </div>

          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-slate-400" />
            <div className="flex gap-1.5 flex-wrap">
              {STATUS_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => setStatus(option)}
                  className="px-3 py-1.5 rounded-lg text-[11px] font-bold uppercase tracking-wide transition-all"
                  style={{ background: status === option ? "#0b1f3a" : "#f1f5f9", color: status === option ? "white" : "#64748b" }}
                >
                  {option}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex gap-1.5 flex-wrap">
              {CATEGORY_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => setCategory(option)}
                  className="px-3 py-1.5 rounded-lg text-[11px] font-bold uppercase tracking-wide transition-all"
                  style={{ background: category === option ? "#7c3aed" : "#f1f5f9", color: category === option ? "white" : "#64748b" }}
                >
                  {option === "all" ? "All Categories" : option}
                </button>
              ))}
            </div>
          </div>
        </div>

        {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          {loading ? (
            <div className="flex items-center justify-center py-14">
              <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
              <span className="ml-2 text-gray-600">Loading feedback...</span>
            </div>
          ) : items.length === 0 ? (
            <div className="px-6 py-14 text-center text-slate-400 text-sm">No feedback entries found.</div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100" style={{ background: "#fafbfc" }}>
                  {[
                    "Clinician",
                    "Clinic",
                    "Category",
                    "Rating",
                    "Feedback",
                    "Case",
                    "Status",
                    "Date",
                  ].map((h) => (
                    <th key={h} className="px-6 py-3 text-left text-[10px] uppercase tracking-widest text-slate-400 font-semibold">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-4">
                      <div>
                        <p className="text-sm font-semibold text-slate-700">
                          {item.is_anonymous ? "Anonymous Clinician" : item.clinician_name || "Clinician"}
                        </p>
                        <p className="text-[10px] text-slate-400">{item.is_anonymous ? "Hidden identity" : item.clinician_email || "—"}</p>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-slate-600">{item.clinic_name || "—"}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded-md text-[10px] font-bold tracking-widest ${categoryBadge(item.category)}`}>
                        {item.category}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-1">
                        {Array.from({ length: 5 }).map((_, index) => (
                          <Star key={index} className={`w-3.5 h-3.5 ${index < item.rating ? "text-amber-400 fill-amber-400" : "text-slate-200"}`} />
                        ))}
                      </div>
                    </td>
                    <td className="px-6 py-4 max-w-xl">
                      <p className="text-sm text-slate-600 line-clamp-2">{item.message}</p>
                    </td>
                    <td className="px-6 py-4 text-xs text-slate-500">
                      {item.case_id ? (
                        <div>
                          <p className="font-semibold text-slate-700">{item.case_id}</p>
                          {item.case_condition && <p className="text-[10px] text-slate-400">{item.case_condition}</p>}
                        </div>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold tracking-widest uppercase ${statusStyle(item.status)}`}>
                        {item.status || "pending"}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-xs text-slate-400">
                      {item.created_at ? new Date(item.created_at).toLocaleString() : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
}