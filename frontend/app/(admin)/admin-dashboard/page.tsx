"use client";

import { useEffect, useState } from "react";
import { Search, Plus } from "lucide-react";
import FairnessChart from "../_components/fairnesschart";
import {
  exportClinicReport,
  getClinicActivityReport,
  getClinicDashboardSummary,
  type DashboardSummary,
} from "@/lib/api/admin";


const ACTIVITY = [  { name: "Dr. Julian Vance",    role: "Chief Pathologist",  action: "New Analysis Created", context: "Patient ID: #4492-Au", time: "2 mins ago",  status: "COMPLETED",  statusStyle: "bg-teal-100 text-teal-700",  avatar: "JV", avatarBg: "#0f4c75" },
  { name: "Sarah Chen",          role: "System Admin",       action: "Policy Update",         context: "User Access Control", time: "14 mins ago", status: "PROCESSING", statusStyle: "bg-blue-100 text-blue-700",   avatar: "SC", avatarBg: "#1a3a5c" },
  { name: "Dr. Elena Rodriguez", role: "Dermatologist",      action: "Export Report",          context: "Monthly Clinical Audit", time: "45 mins ago", status: "COMPLETED", statusStyle: "bg-teal-100 text-teal-700", avatar: "ER", avatarBg: "#0d3d52" },
  { name: "Dr. Kwame Asante",    role: "Senior Clinician",   action: "Model Feedback",         context: "Case DX-9821",       time: "1 hr ago",    status: "REVIEWED",   statusStyle: "bg-slate-100 text-slate-600", avatar: "KA", avatarBg: "#2d4a2d" },
];

const STAT_CARDS = [
  { label: "Total Users",       value: "1,284", delta: "+12% vs last month",  positive: true,  icon: "👤", borderColor: "#0d2444" },
  { label: "Total Diagnoses",   value: "42,901", delta: "+5.2k active sessions", positive: true,  icon: "🔬", borderColor: "#0d7070" },
  { label: "IQA Rejection Rate",value: "2.4%",   delta: "-0.8% improvement",  positive: true,  icon: "📋", borderColor: "#b45309" },
  { label: "Avg. Confidence",   value: "94.8%",  delta: "Global model performance", positive: true, icon: "✅", borderColor: "#065f46" },
];

const ZERO_STAT_CARDS = [
  { label: "Total Users", value: "0", delta: "Loading live data", positive: true, icon: "👤", borderColor: "#0d2444" },
  { label: "Total Diagnoses", value: "0", delta: "Loading live data", positive: true, icon: "🔬", borderColor: "#0d7070" },
  { label: "IQA Rejection Rate", value: "0%", delta: "Loading live data", positive: true, icon: "📋", borderColor: "#b45309" },
  { label: "Avg. Confidence", value: "0%", delta: "Loading live data", positive: true, icon: "✅", borderColor: "#065f46" },
];

type ActivityRow = {
  name: string;
  role: string;
  action: string;
  context: string;
  time: string;
  status: string;
  statusStyle: string;
  avatar: string;
  avatarBg: string;
};

function formatRelativeTime(value: unknown): string {
  if (typeof value !== "string" || !value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const diffMs = Date.now() - date.getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes} min${minutes === 1 ? "" : "s"} ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hr${hours === 1 ? "" : "s"} ago`;
  const days = Math.floor(hours / 24);
  return `${days} day${days === 1 ? "" : "s"} ago`;
}

function initials(value: string): string {
  return value
    .split(" ")
    .filter(Boolean)
    .map((word) => word[0])
    .join("")
    .slice(0, 2)
    .toUpperCase() || "NA";
}

function mapActivityRow(item: unknown): ActivityRow {
  const record = item && typeof item === "object" ? (item as Record<string, unknown>) : {};
  const name = String(
    record.full_name ?? record.user_name ?? record.name ?? record.actor_name ?? record.user ?? "Unknown User"
  );
  const role = String(record.role ?? record.actor_role ?? record.user_role ?? "System User");
  const action = String(record.action ?? record.event ?? record.type ?? record.title ?? "Activity");
  const context = String(record.context ?? record.details ?? record.message ?? record.description ?? "—");
  const status = String(record.status ?? "COMPLETED").toUpperCase();
  const lowerStatus = status.toLowerCase();
  const statusStyle =
    lowerStatus.includes("process")
      ? "bg-blue-100 text-blue-700"
      : lowerStatus.includes("review")
        ? "bg-slate-100 text-slate-600"
        : lowerStatus.includes("fail") || lowerStatus.includes("error")
          ? "bg-rose-100 text-rose-700"
          : "bg-teal-100 text-teal-700";
  const avatarBg = String(record.avatarBg ?? record.avatar_bg ?? "#0f4c75");
  const avatar = String(record.avatar ?? record.initials ?? initials(name));

  return {
    name,
    role,
    action,
    context,
    time: formatRelativeTime(record.created_at ?? record.time ?? record.timestamp),
    status,
    statusStyle,
    avatar,
    avatarBg,
  };
}


export default function AdminDashboard() {
  const [chartView, setChartView] = useState<"weekly" | "monthly">("weekly");
  const [activitySearch, setActivitySearch] = useState("");
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [activity, setActivity] = useState<ActivityRow[]>(ACTIVITY as ActivityRow[]);

  useEffect(() => {
    let mounted = true;

    const loadDashboard = async () => {
      try {
        const [summaryData, activityData] = await Promise.all([
          getClinicDashboardSummary(),
          getClinicActivityReport({ page: 1, limit: 20 }),
        ]);

        if (!mounted) return;

        setSummary(summaryData);
        setActivity((activityData || []).map((item) => mapActivityRow(item)));
      } catch (error) {
        console.error(error);
      }
    };

    void loadDashboard();

    return () => {
      mounted = false;
    };
  }, []);

  const filteredActivity = activity.filter((a) =>
    activitySearch === "" ||
    a.name.toLowerCase().includes(activitySearch.toLowerCase()) ||
    a.action.toLowerCase().includes(activitySearch.toLowerCase())
  );

  const statsToRender = summary
    ? [
        { label: "Total Users", value: summary.total_clinicians.toLocaleString(), delta: "Live data", positive: true, icon: "👤", borderColor: "#0d2444" },
        { label: "Total Diagnoses", value: summary.total_cases.toLocaleString(), delta: "Live data", positive: true, icon: "🔬", borderColor: "#0d7070" },
        { label: "IQA Rejection Rate", value: `${summary.iqa_fail_rate}%`, delta: "Live data", positive: true, icon: "📋", borderColor: "#b45309" },
        { label: "Avg. Confidence", value: `${summary.avg_confidence}%`, delta: "Live data", positive: true, icon: "✅", borderColor: "#065f46" },
      ]
    : ZERO_STAT_CARDS;

  const handleExport = async () => {
    try {
      await exportClinicReport();
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
        {/* Content */}
        <main className="flex-1 px-8 py-7 overflow-auto space-y-6">

          {/* ── Stat cards ── */}
          <div className="grid grid-cols-4 gap-4 animate-fade-up">
            {statsToRender.map(({ label, value, delta, positive, icon, borderColor }, i) => (
              <div
                key={label}
                className="card-lift bg-white rounded-xl p-5 border-l-4 shadow-sm"
                style={{ borderLeftColor: borderColor, animationDelay: `${i * 0.08}s` }}
              >
                <div className="flex items-start justify-between mb-4">
                  <p className="text-[10px] uppercase tracking-widest font-semibold text-slate-400">{label}</p>
                  <span className="text-xl">{icon}</span>
                </div>
                <p className="text-[28px] font-bold text-slate-800 leading-none mb-2" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>{value}</p>
                <p className={`text-xs font-medium ${positive ? "text-teal-600" : "text-rose-500"}`}>{delta}</p>
              </div>
            ))}
          </div>

          

          {/* ── Recent User Activity ── */}
          <div className="bg-white rounded-xl shadow-sm overflow-hidden">
            <div className="px-6 py-4 flex items-center justify-between border-b border-slate-100">
              <div>
                <h2 className="text-base font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>Recent User Activity</h2>
                <p className="text-xs text-slate-400 mt-0.5">Live audit log across all clinician accounts</p>
              </div>
              <div className="flex items-center gap-3">
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2"><Search className="w-4 h-4" /></span>
                  <input
                    value={activitySearch}
                    onChange={(e) => setActivitySearch(e.target.value)}
                    placeholder="Filter activity..."
                    className="pl-9 pr-4 py-2 text-sm bg-slate-50 border border-slate-200 rounded-lg w-52 focus:outline-none focus:ring-2 focus:ring-slate-200 transition-all text-slate-600 placeholder:text-slate-300"
                  />
                </div>
                <button onClick={() => void handleExport()} className="flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold text-white transition-all hover:opacity-90"
                  style={{ background: "linear-gradient(135deg, #1c398e, #1c398e)" }}>

                  <Plus className="h-4 w-4" />Export
                </button>
              </div>
            </div>

            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100" style={{ background: "#fafbfc" }}>
                  {["User", "Action", "Context", "Time", "Status"].map((h) => (
                    <th key={h} className="px-6 py-3 text-left text-[10px] uppercase tracking-widest text-slate-400 font-semibold">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {filteredActivity.map((row) => (
                  <tr key={row.name} className="row-hover transition-colors cursor-pointer">
                    {/* User */}
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white shrink-0"
                          style={{ background: row.avatarBg }}>
                          {row.avatar}
                        </div>
                        <div>
                          <p className="text-xs font-bold text-slate-700">{row.name}</p>
                          <p className="text-[10px] text-slate-400">{row.role}</p>
                        </div>
                      </div>
                    </td>
                    {/* Action */}
                    <td className="px-6 py-4">
                      <span className="text-sm text-slate-700 font-medium">{row.action}</span>
                    </td>
                    {/* Context */}
                    <td className="px-6 py-4">
                      <span className="text-sm text-slate-500">{row.context}</span>
                    </td>
                    {/* Time */}
                    <td className="px-6 py-4">
                      <span className="text-xs text-slate-400">{row.time}</span>
                    </td>
                    {/* Status */}
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold tracking-widest ${row.statusStyle}`}>
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
                {filteredActivity.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-6 py-10 text-center text-sm text-slate-300">No activity matches your filter.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </main>
    </div>
  );
}
