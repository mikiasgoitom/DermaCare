"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import ConfidenceBar from "../_components/confidencebar";
import { Microscope, Plus, Check, TrendingUp, Bell, Zap, Shield, Loader2 } from "lucide-react";
import { getClinicianDashboardSummary } from "@/lib/api/auth";

type DashboardSummary = Awaited<ReturnType<typeof getClinicianDashboardSummary>>;

const GUIDELINES = [
  { label: "Good Focus", desc: "Ensure the lesion is sharp and centered." },
  { label: "Uniform Lighting", desc: "Avoid direct glare or heavy shadowing." },
  { label: "Scale Marker", desc: "Place a metric ruler next to the lesion." },
  { label: "Multiple Angles", desc: "Capture top-down and lateral views." },
];

function confColor(v: number) {
  if (v >= 95) return "#0d9488";
  if (v >= 92) return "#0ea5e9";
  if (v >= 89) return "#f59e0b";
  return "#ef4444";
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const recentCases = summary?.recent_cases ?? [];

  useEffect(() => {
    const load = async () => {
      try {
        setSummary(await getClinicianDashboardSummary());
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  const stats = [
    {
      label: "Total Analyses",
      value: String(summary?.total_analyses ?? 0),
      badge: "+ live",
      BadgeIcon: TrendingUp,
      badgeColor: "text-emerald-600",
      borderColor: "border-l-[#0f2744]",
      iconBg: "bg-[#eef3f9]",
      Icon: Microscope,
      iconColor: "text-[#0f2744]",
    },
    {
      label: "Pending Reviews",
      value: String(summary?.pending_reviews ?? 0),
      badge: "Priority",
      BadgeIcon: null,
      badgeColor: "text-amber-500",
      borderColor: "border-l-amber-400",
      iconBg: "bg-amber-50",
      Icon: Bell,
      iconColor: "text-amber-500",
    },
    {
      label: "Avg. Confidence",
      value: `${Math.round((summary?.avg_confidence ?? 0) * 100) / 100}%`,
      badge: "High Precision",
      BadgeIcon: null,
      badgeColor: "text-teal-600",
      borderColor: "border-l-teal-500",
      iconBg: "bg-teal-50",
      Icon: Shield,
      iconColor: "text-teal-600",
    },
    {
      label: "System Uptime",
      value: summary?.system_uptime ?? "--",
      badge: "Active",
      BadgeIcon: null,
      badgeColor: "text-[#0f2744]",
      borderColor: "border-l-[#0f2744]",
      iconBg: "bg-[#eef3f9]",
      Icon: Zap,
      iconColor: "text-[#0f2744]",
    },
  ];

  return (
    <div className="flex-1 flex flex-col bg-[#f4f7fb]">
      <main className="flex-1 px-8 py-7 overflow-auto space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[#0f2744]">Welcome Back</h1>
            <p className="text-sm text-gray-500 mt-0.5">Here is the latest overview of your clinical activity.</p>
          </div>
          <Link
            href="/upload"
            className="flex items-center gap-2 bg-blue-900 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-2.5 rounded-xl shadow-md transition-all active:scale-95"
          >
            <Plus className="w-4 h-4" /> Start New Analysis
          </Link>
        </div>

        <div className="grid grid-cols-4 gap-4">
          {stats.map(({ label, value, badge, BadgeIcon, badgeColor, borderColor, iconBg, Icon, iconColor }) => (
            <div key={label} className={`bg-white rounded-xl p-5 border-l-4 ${borderColor} shadow-sm flex flex-col gap-4`}>
              <div className="flex items-start justify-between">
                <div className={`w-10 h-10 rounded-lg ${iconBg} flex items-center justify-center`}>
                  <span className={iconColor}><Icon /></span>
                </div>
                <span className={`flex items-center gap-1 text-xs font-semibold ${badgeColor}`}>
                  {BadgeIcon ? <BadgeIcon className="w-3.5 h-3.5" /> : null}{badge}
                </span>
              </div>
              <div>
                <p className="text-[11px] text-gray-400 uppercase tracking-widest font-medium">{label}</p>
                <p className="text-2xl font-bold text-[#0f2744] mt-0.5">{value}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="flex gap-5">
          <div className="flex-1 bg-white rounded-xl shadow-sm overflow-hidden">
            <div className="px-6 py-4 flex items-center justify-between border-b border-gray-100">
              <h2 className="text-sm font-bold text-[#0f2744] uppercase tracking-widest">Recent Analyses</h2>
              <Link href="/history" className="text-xs text-[#0f2744] font-semibold hover:underline">View All History</Link>
            </div>
            {loading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
                <span className="ml-2 text-gray-600">Loading summary...</span>
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 text-[10px] uppercase tracking-widest text-gray-400 font-semibold">
                    {["Case ID", "Condition", "Confidence", "Date", "Status"].map((h) => (
                      <th key={h} className="px-6 py-3 text-left">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-50">
                  {recentCases.map((row) => (
                    <tr key={row.id} className="hover:bg-[#f8fafd] transition-colors cursor-pointer">
                      <td className="px-6 py-4 font-bold text-[#0f2744] text-xs">{row.id}</td>
                      <td className="px-6 py-4 text-gray-700">{row.predicted_condition ?? "Pending"}</td>
                      <td className="px-6 py-4"><ConfidenceBar value={Math.round((row.confidence_score ?? 0) * 100)} /></td>
                      <td className="px-6 py-4 text-gray-500 text-xs">{new Date(row.created_at).toLocaleDateString()}</td>
                      <td className="px-6 py-4">
                        <span className="px-2.5 py-1 rounded-md text-[10px] font-bold tracking-widest bg-emerald-100 text-emerald-700">
                          {row.status ?? "PENDING"}
                        </span>
                      </td>
                    </tr>
                  ))}
                  {!loading && recentCases.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-6 py-10 text-center text-gray-400 text-sm">No analyses found.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            )}
          </div>

          <div className="w-60 flex flex-col gap-4">
            <div className="bg-blue-900 rounded-xl p-5 flex-1">
              <div className="flex items-center gap-2 mb-4">
                <div className="w-5 h-5 rounded-full bg-white/20 flex items-center justify-center">
                  <span className="text-white text-[10px] font-bold">i</span>
                </div>
                <h3 className="text-white text-xs font-bold uppercase tracking-widest">Analysis Guidelines</h3>
              </div>
              <ul className="space-y-3.5">
                {GUIDELINES.map(({ label, desc }) => (
                  <li key={label} className="flex gap-2.5">
                    <div className="w-5 h-5 rounded-full bg-teal-500 flex items-center justify-center shrink-0 mt-0.5">
                      <span className="text-white"><Check className="w-3.5 h-3.5" /></span>
                    </div>
                    <div>
                      <p className="text-white text-xs font-semibold leading-tight">{label}</p>
                      <p className="text-white/50 text-[10px] leading-snug mt-0.5">{desc}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>

            <div className="bg-white rounded-xl p-5 shadow-sm">
              <p className="text-[10px] uppercase tracking-widest text-gray-400 font-semibold mb-3">System Health</p>
              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className="text-xs text-gray-600 font-medium">Model Version</span>
                  <span className="text-xs font-bold text-[#0f2744]">Live backend</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-xs text-gray-600 font-medium">API Latency</span>
                  <span className="text-xs font-bold text-teal-600">{summary ? "OK" : "Loading"}</span>
                </div>
                <div className="mt-3 pt-3 border-t border-gray-100">
                  <div className="flex items-center gap-1.5">
                    <div className="w-2 h-2 rounded-full bg-teal-500 animate-pulse" />
                    <span className="text-[10px] text-gray-400">{summary?.system_uptime ?? "Connecting to backend..."}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
