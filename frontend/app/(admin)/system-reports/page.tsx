"use client";

import { useEffect, useState } from "react";
import { ArrowRight, FileDown, Loader2 } from "lucide-react";
import FairnessBar from "../_components/fairnessbar";
import ModelPerformanceChart from "../_components/performanceChart";
import ConditionMixDonut from "../_components/conditionMix";
import SentimentIcon from "../_components/sentiment";
import IQAFailuresChart from "../_components/iqafailures";
import { exportClinicReport, getClinicDashboardSummary, getClinicFairnessReport, getClinicActivityReport } from "@/lib/api/admin";
import { getFeedback, type FeedbackItem } from "@/lib/api/feedback";

export default function SystemReportsPage() {
  const [exporting, setExporting] = useState(false);
  const [summary, setSummary] = useState<Awaited<ReturnType<typeof getClinicDashboardSummary>> | null>(null);
  const [feedback, setFeedback] = useState<FeedbackItem[]>([]);
  const [fairness, setFairness] = useState<Record<string, number> | null>(null);
  const [activity, setActivity] = useState<Awaited<ReturnType<typeof getClinicActivityReport>>>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [summaryData, fairnessData, activityData, feedbackData] = await Promise.all([
          getClinicDashboardSummary(),
          getClinicFairnessReport(),
          getClinicActivityReport({ page: 1, limit: 8 }),
          getFeedback(),
        ]);
        setSummary(summaryData);
        setFairness(fairnessData);
        setActivity(activityData);
        setFeedback(feedbackData);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  const handleExport = async () => {
    setExporting(true);
    try {
      await exportClinicReport();
    } finally {
      setExporting(false);
    }
  };

  const stats = summary
    ? [
        { label: "Total Analyses", value: String(summary.total_cases), delta: "Live", positive: true, icon: "🔬", iconBg: "#eef3f9", borderColor: "#0d2444" },
        { label: "IQA Rejection %", value: `${Math.round(summary.iqa_fail_rate * 100) / 100}%`, delta: "Live", positive: true, icon: "📋", iconBg: "#fef9ec", borderColor: "#d97706" },
        { label: "Avg Confidence", value: `${Math.round(summary.avg_confidence * 100) / 100}%`, delta: "Live", positive: true, icon: "✅", iconBg: "#ecfdf5", borderColor: "#059669" },
        { label: "Pending Reviews", value: String(summary.pending_reviews), delta: "Live", positive: false, icon: "🚩", iconBg: "#fef2f2", borderColor: "#dc2626" },
      ]
    : [];

  return (
    <div className="flex-1 flex flex-col min-h-screen overflow-hidden" style={{ fontFamily: "'DM Sans', system-ui, sans-serif" }}>
      <main className="flex-1 px-8 py-7 overflow-auto space-y-5">
        <div className="flex items-start justify-between fade-in">
          <div>
            <h1 className="text-2xl font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
              System Intelligence Report
            </h1>
            <p className="text-sm text-slate-400 mt-0.5">Real-time clinical model metrics and diagnostic accuracy oversight.</p>
          </div>
          <button
            onClick={() => void handleExport()}
            className="flex items-center gap-2 text-sm font-bold px-5 py-2.5 rounded-xl text-white transition-all active:scale-95 hover:opacity-90 bg-blue-900"
          >
            {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileDown className="w-4 h-4" />}
            {exporting ? "Exporting…" : "Export PDF"}
          </button>
        </div>

        <div className="grid grid-cols-4 gap-4">
          {stats.map(({ label, value, delta, positive, icon, iconBg, borderColor }) => (
            <div key={label} className="bg-white rounded-xl p-5 border-l-4 shadow-sm fade-in" style={{ borderLeftColor: borderColor }}>
              <div className="flex items-start justify-between mb-3">
                <div className="w-9 h-9 rounded-lg flex items-center justify-center text-lg" style={{ background: iconBg }}>{icon}</div>
                <span className={`text-xs font-bold flex items-center gap-0.5 ${positive ? "text-teal-600" : "text-rose-500"}`}>
                  {positive ? "↗" : "△"}{delta}
                </span>
              </div>
              <p className="text-[10px] uppercase tracking-widest font-semibold text-slate-400 mb-1">{label}</p>
              <p className="text-[26px] font-bold text-slate-800 leading-none" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>{value}</p>
            </div>
          ))}
        </div>

        <div className="flex gap-5">
          <div className="flex-1 bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h2 className="text-sm font-bold text-slate-700 uppercase tracking-widest">Model Performance Matrix</h2>
                <p className="text-xs text-slate-400 mt-0.5">Confidence vs IQA Pass Rate</p>
              </div>
            </div>
            <ModelPerformanceChart />
          </div>

          <div className="w-64 bg-white rounded-xl shadow-sm p-6 flex flex-col shrink-0">
            <h2 className="text-sm font-bold text-slate-700 uppercase tracking-widest mb-4">Condition Mix</h2>
            <div className="flex-1 flex items-center justify-center">
              <ConditionMixDonut />
            </div>
          </div>
        </div>

        <div className="flex gap-5">
          <div className="flex-1 bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-5">
              <h2 className="text-sm font-bold text-slate-700 uppercase tracking-widest">Fairness Analysis</h2>
              <button className="flex items-center gap-1 text-xs font-semibold text-teal-600 hover:text-teal-700 transition-colors">
                View Deep-Dive <ArrowRight className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-4">
              <FairnessBar label="Type I–II" pct={fairness?.["Type I–II"] ?? 0} />
              <FairnessBar label="Type III–IV" pct={fairness?.["Type III–IV"] ?? 0} />
              <FairnessBar label="Type V–VI" pct={fairness?.["Type V–VI"] ?? 0} />
            </div>
          </div>

          <div className="flex-1 bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-sm font-bold text-slate-700 uppercase tracking-widest mb-5">IQA Failures</h2>
            <IQAFailuresChart />
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <div className="px-6 py-4 flex items-center justify-between border-b border-slate-100">
            <div>
              <h2 className="text-sm font-bold text-slate-700 uppercase tracking-widest">Recent Clinician Feedback</h2>
              <p className="text-xs text-slate-400 mt-0.5">Sentiment analysis across recent case submissions</p>
            </div>
            <span className="text-[10px] font-bold uppercase tracking-widest px-2.5 py-1 rounded-lg" style={{ background: "#f1f5f9", color: "#64748b" }}>
              {feedback.length} Entries
            </span>
          </div>

          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
              <span className="ml-2 text-gray-600">Loading reports...</span>
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100" style={{ background: "#fafbfc" }}>
                  {["Clinician", "Case", "Sent.", "Comments", "Action"].map((h) => (
                    <th key={h} className="px-6 py-3 text-left text-[10px] uppercase tracking-widest text-slate-400 font-semibold">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {feedback.map((row) => (
                  <tr key={row.id} className="row-hover transition-colors cursor-pointer">
                    <td className="px-6 py-4">
                      <p className="text-sm font-bold text-slate-700">{row.category}</p>
                      <p className="text-[10px] text-slate-400">{row.created_at}</p>
                    </td>
                    <td className="px-6 py-4">
                      <span className="text-xs font-mono font-semibold text-slate-500">{row.case_id ?? "—"}</span>
                    </td>
                    <td className="px-6 py-4">
                      <SentimentIcon sentiment={row.rating >= 4 ? "positive" : row.rating <= 2 ? "negative" : "neutral"} />
                    </td>
                    <td className="px-6 py-4 max-w-xs">
                      <p className="text-sm text-slate-500 truncate">{row.message}</p>
                    </td>
                    <td className="px-6 py-4">
                      <button className="w-7 h-7 flex items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-teal-600 transition-colors">
                        <ArrowRight className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-700 uppercase tracking-widest">Recent Activity</h2>
              <p className="text-xs text-slate-400 mt-0.5">Latest case activity inside the clinic</p>
            </div>
            <span className="text-[10px] font-bold uppercase tracking-widest px-2.5 py-1 rounded-lg" style={{ background: "#f1f5f9", color: "#64748b" }}>
              {activity.length} Events
            </span>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100" style={{ background: "#fafbfc" }}>
                {["Case", "Condition", "Confidence", "Status", "Date"].map((h) => (
                  <th key={h} className="px-6 py-3 text-left text-[10px] uppercase tracking-widest text-slate-400 font-semibold">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {activity.map((row) => (
                <tr key={row.id} className="row-hover transition-colors cursor-pointer">
                  <td className="px-6 py-4 text-xs font-mono font-bold text-slate-700">{row.id}</td>
                  <td className="px-6 py-4 text-sm text-slate-600">{row.predicted_condition ?? "—"}</td>
                  <td className="px-6 py-4 text-sm text-slate-600">{Math.round((row.confidence_score ?? 0) * 100)}%</td>
                  <td className="px-6 py-4 text-sm text-slate-600">{row.status ?? "—"}</td>
                  <td className="px-6 py-4 text-xs text-slate-400">{row.created_at ? new Date(row.created_at).toLocaleDateString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
}
