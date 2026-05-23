"use client";

import { useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  Check,
  Shield,
  CloudUpload,
  Image as ImageIcon,
  ArrowRight,
  Info,
  X,
  SquareCheckBig,
  Lock,
  Loader2,
  FileText,
  Eye,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";

import { predictImage, type InferenceResult } from "@/lib/api/ai";
import type { AnalysisResult } from "@/lib/api/analyses";

type UploadPrediction = {
  rank: number;
  class_id: number;
  class_name: string;
  confidence: number;
  bounding_box: number[] | null;
};

type UploadAnalysisSummary = AnalysisResult & {
  iqa_rejection_reason?: string | null;
  predictions?: UploadPrediction[];
};

const QUALITY_REQS = [
  "Optimal focus on the lesion",
  "Uniform clinical lighting",
  "Minimum resolution: 1024px",
  "Center lesion in frame",
];

const formatCondition = (value: string) =>
  value
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");

const riskTone = (risk: AnalysisResult["risk"]) => {
  if (risk === "high") {
    return {
      bg: "bg-rose-100",
      text: "text-rose-700",
    };
  }

  if (risk === "medium") {
    return {
      bg: "bg-amber-100",
      text: "text-amber-700",
    };
  }

  return {
    bg: "bg-emerald-100",
    text: "text-emerald-700",
  };
};

export default function UploadPage() {
  const router = useRouter();

  const [dragOver, setDragOver] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [result, setResult] = useState<UploadAnalysisSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback((f: File | null | undefined) => {
    if (!f) return;

    setError(null);
    setSuccessMessage(null);
    setResult(null);

    setFile(f);

    const reader = new FileReader();

    reader.onload = (e) => {
      setPreview(e.target?.result as string);
    };

    reader.readAsDataURL(f);
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      handleFile(e.dataTransfer.files[0]);
    },
    [handleFile]
  );

  const clearFile = () => {
    setFile(null);
    setPreview(null);
    setResult(null);
  };

  const handleSubmit = useCallback(async () => {
    if (!file) return;

    setIsSubmitting(true);
    setError(null);
    setSuccessMessage(null);

    try {
      const inference: InferenceResult = await predictImage(file);

      const mapped: UploadAnalysisSummary = {
        id: String(Date.now()),
        condition:
          inference.predicted_condition ??
          inference.predictions?.[0]?.class_name ??
          "Unknown",

        confidence: Math.round(
          (inference.confidence_score ??
            inference.predictions?.[0]?.confidence ??
            0) * 100
        ),

        risk:
          (inference.risk_level as AnalysisResult["risk"]) ?? "low",

        date: new Date().toISOString(),
        status: "completed",
        clinician_id: "",
        clinic_id: undefined,

        iqa_score: inference.iqa_score ?? null,
        iqa_passed: inference.iqa_passed ?? null,
        iqa_rejection_reason:
          inference.iqa_rejection_reason ?? null,

        predictions: inference.predictions,
      };

      setResult(mapped);

      setSuccessMessage(
        "Clinical summary generated successfully."
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to process analysis"
      );
    } finally {
      setIsSubmitting(false);
    }
  }, [file]);

  return (
    <div className="flex-1 flex flex-col bg-[#f4f7fb]">
      <main className="flex-1 px-6 lg:px-10 py-8 overflow-auto max-w-[1600px] mx-auto w-full">
        {/* HEADER */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-[#0f2744]">
            AI Skin Analysis
          </h1>

          <p className="text-sm text-slate-500 mt-2 max-w-2xl leading-relaxed">
            Upload a high-resolution dermatoscopic image for AI-powered
            clinical decision support and lesion assessment.
          </p>
        </div>

        {/* ALERTS */}
        {error && (
          <div className="mb-6 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {successMessage && (
          <div className="mb-6 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
            {successMessage}
          </div>
        )}

        {/* MAIN LAYOUT */}
        <div
          className={`grid gap-6 items-start ${
            result
              ? "lg:grid-cols-[340px_1fr]"
              : "lg:grid-cols-[1fr_auto]"
          }`}
        >
          {/* LEFT COLUMN - UPLOAD */}
          <div>
            {/* UPLOAD AREA */}
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={onDrop}
              className={`relative border-2 border-dashed rounded-3xl transition-all duration-300 overflow-hidden flex items-center justify-center ${
                dragOver
                  ? "border-teal-400 bg-teal-50"
                  : file
                  ? "border-slate-200 bg-white"
                  : "border-slate-300 bg-white hover:border-[#0f2744]/40"
              }`}
              style={{
                minHeight: result ? 220 : 420,
              }}
            >
              {preview ? (
                <div className="relative w-full">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={preview}
                    alt="Preview"
                    className="w-full object-cover"
                    style={{
                      maxHeight: result ? 240 : 420,
                    }}
                  />

                  <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" />

                  <button
                    onClick={clearFile}
                    className="absolute top-4 right-4 w-10 h-10 rounded-full bg-white/90 backdrop-blur flex items-center justify-center shadow-lg hover:bg-white transition"
                  >
                    <X className="w-5 h-5 text-slate-700" />
                  </button>

                  <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between">
                    <div className="bg-white/90 backdrop-blur rounded-xl px-4 py-2 flex items-center gap-2">
                      <ImageIcon className="w-4 h-4 text-[#0f2744]" />

                      <span className="text-sm font-medium text-[#0f2744] truncate max-w-[180px]">
                        {file?.name}
                      </span>
                    </div>

                    <span className="bg-emerald-500 text-white text-xs font-bold px-3 py-1 rounded-lg">
                      READY
                    </span>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center py-20 px-8 text-center">
                  <div
                    className={`w-24 h-24 rounded-3xl flex items-center justify-center mb-6 ${
                      dragOver
                        ? "bg-teal-100 text-teal-600"
                        : "bg-slate-100 text-slate-400"
                    }`}
                  >
                    <CloudUpload className="w-10 h-10" />
                  </div>

                  <h2 className="text-xl font-bold text-[#0f2744] mb-2">
                    Upload Clinical Image
                  </h2>

                  <p className="text-sm text-slate-400 mb-8 max-w-md">
                    Drag and drop your dermoscopy image or browse files
                    from your device.
                  </p>

                  <button
                    onClick={() => inputRef.current?.click()}
                    className="bg-[#0f2744] hover:bg-[#123961] text-white px-7 py-3 rounded-2xl font-semibold shadow-lg transition"
                  >
                    Browse Files
                  </button>

                  <input
                    ref={inputRef}
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) =>
                      handleFile(e.target.files?.[0])
                    }
                  />
                </div>
              )}
            </div>
          </div>

          {/* RIGHT COLUMN - INFO */}
          {!result && (
            <div className="space-y-5 lg:max-w-[340px]">
              {/* SECURITY */}
              <div className="bg-[#0f2744] rounded-3xl p-6 relative overflow-hidden">
                  <div className="absolute -bottom-8 -right-8 opacity-10">
                    <Lock className="w-32 h-32 text-white" />
                  </div>

                  <div className="flex items-center gap-2 mb-4">
                    <Shield className="w-5 h-5 text-teal-400" />

                    <h3 className="text-xs uppercase tracking-[0.2em] text-white/70 font-bold">
                      Privacy & Security
                    </h3>
                  </div>

                  <p className="text-sm text-white/70 leading-relaxed">
                    Clinical images are processed securely and are not
                    permanently stored unless explicitly enabled.
                  </p>
                </div>

                {/* QUALITY */}
                <div className="bg-white rounded-3xl p-6 border border-slate-200">
                  <div className="flex items-center gap-2 mb-5">
                    <SquareCheckBig className="w-5 h-5 text-[#0f2744]" />

                    <h3 className="text-xs uppercase tracking-[0.2em] text-[#0f2744] font-bold">
                      Quality Requirements
                    </h3>
                  </div>

                  <ul className="space-y-4">
                    {QUALITY_REQS.map((req) => (
                      <li
                        key={req}
                        className="flex items-center gap-3"
                      >
                        <div className="w-5 h-5 rounded-full bg-emerald-500 flex items-center justify-center">
                          <Check className="w-3 h-3 text-white" />
                        </div>

                        <span className="text-sm text-slate-700">
                          {req}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
            </div>
          )}

          {/* RESULTS */}
          {result && (
            <div className="sticky top-6 space-y-5">
              {/* HERO CARD */}
              <div className="rounded-3xl bg-gradient-to-r from-[#0f2744] to-[#123961] p-7 text-white shadow-xl">
                <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-6">
                  <div>
                    <p className="text-xs uppercase tracking-[0.2em] text-white/60 mb-3">
                      AI Prediction
                    </p>

                    <h2 className="text-4xl font-bold leading-tight">
                      {formatCondition(result.condition)}
                    </h2>

                    <p className="text-white/70 mt-3">
                      Primary detected skin condition
                    </p>

                    <div className="mt-5">
                      <span
                        className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold ${
                          riskTone(result.risk).bg
                        } ${riskTone(result.risk).text}`}
                      >
                        <span className="w-2 h-2 rounded-full bg-current" />
                        {result.risk.toUpperCase()} RISK
                      </span>
                    </div>
                  </div>

                  <div className="bg-white/10 backdrop-blur rounded-3xl px-6 py-5 min-w-[180px]">
                    <p className="text-xs uppercase tracking-widest text-white/60 mb-2">
                      Confidence
                    </p>

                    <p className="text-5xl font-bold">
                      {result.confidence}%
                    </p>
                  </div>
                </div>
              </div>

              {/* STATS */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {/* QUALITY */}
                <div className="rounded-3xl bg-white border border-slate-200 p-5">
                  <p className="text-xs uppercase tracking-widest text-slate-400 mb-3">
                    Image Quality
                  </p>

                  <div className="flex items-center justify-between">
                    <p className="text-3xl font-bold text-[#0f2744]">
                      {Math.round(
                        (result.iqa_score ?? 0) * 100
                      )}
                      %
                    </p>

                    {result.iqa_passed ? (
                      <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                    ) : (
                      <AlertTriangle className="w-6 h-6 text-rose-600" />
                    )}
                  </div>

                  <p className="text-sm text-slate-500 mt-3">
                    {result.iqa_passed
                      ? "Image passed quality checks"
                      : "Quality review recommended"}
                  </p>
                </div>

                {/* RESULT */}
                <div className="rounded-3xl bg-white border border-slate-200 p-5">
                  <p className="text-xs uppercase tracking-widest text-slate-400 mb-3">
                    Primary Finding
                  </p>

                  <p className="text-2xl font-bold text-[#0f2744] leading-tight">
                    {formatCondition(result.condition)}
                  </p>
                </div>

                {/* STATUS */}
                <div className="rounded-3xl bg-white border border-slate-200 p-5">
                  <p className="text-xs uppercase tracking-widest text-slate-400 mb-3">
                    Analysis Status
                  </p>

                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5 text-emerald-600" />

                    <span className="font-semibold text-[#0f2744]">
                      Completed
                    </span>
                  </div>
                </div>
              </div>

              {/* PREDICTIONS */}
              <div className="rounded-3xl bg-white border border-slate-200 p-6">
                <div className="flex items-center justify-between mb-6">
                  <div>
                    <p className="text-xs uppercase tracking-[0.2em] text-[#0f2744] font-bold">
                      Ranked Predictions
                    </p>

                    <p className="text-sm text-slate-400 mt-1">
                      Top AI model outputs
                    </p>
                  </div>

                  <FileText className="w-5 h-5 text-slate-400" />
                </div>

                <div className="space-y-3">
                  {result.predictions?.slice(0, 5).map((prediction) => {
                    const pct = Math.round(
                      prediction.confidence * 100
                    );

                    return (
                      <div
                        key={prediction.rank}
                        className="rounded-2xl border border-slate-200 p-4 bg-slate-50"
                      >
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-3">
                            <div
                              className={`w-9 h-9 rounded-xl flex items-center justify-center text-sm font-bold ${
                                prediction.rank === 1
                                  ? "bg-[#0d7070] text-white"
                                  : "bg-slate-200 text-slate-700"
                              }`}
                            >
                              #{prediction.rank}
                            </div>

                            <span className="font-semibold text-[#0f2744]">
                              {formatCondition(
                                prediction.class_name
                              )}
                            </span>
                          </div>

                          <span className="text-sm font-bold text-slate-700">
                            {pct}%
                          </span>
                        </div>

                        <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${
                              prediction.rank === 1
                                ? "bg-[#0d7070]"
                                : "bg-slate-400"
                            }`}
                            style={{
                              width: `${Math.max(pct, 3)}%`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* NOTE */}
              <div className="rounded-3xl border border-slate-200 bg-white p-6">
                <div className="flex items-start gap-4">
                  <AlertTriangle className="w-6 h-6 text-amber-500 shrink-0 mt-1" />

                  <div>
                    <h3 className="font-semibold text-[#0f2744] mb-2">
                      Clinical Note
                    </h3>

                    <p className="text-sm text-slate-500 leading-relaxed">
                      The AI identified{" "}
                      <span className="font-semibold text-slate-700">
                        {formatCondition(result.condition)}
                      </span>{" "}
                      as the most likely condition with{" "}
                      <span className="font-semibold text-slate-700">
                        {result.confidence}%
                      </span>{" "}
                      confidence. This output should support
                      clinician assessment and not replace professional
                      diagnosis.
                    </p>
                  </div>
                </div>
              </div>

              {/* ACTION */}
              {/* <button
                onClick={() => router.push("/analysis")}
                className="w-full inline-flex items-center justify-center gap-2 rounded-3xl bg-[#0f2744] hover:bg-[#123961] px-6 py-4 text-white font-semibold shadow-lg transition"
              >
                <Eye className="w-5 h-5" />

                Open Analysis Workspace
              </button> */}
            </div>
          )}
        </div>
      </main>

      {/* BOTTOM BAR */}
      <div className="bg-white border-t border-slate-200 px-6 lg:px-10 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-400">
          <Info className="w-4 h-4" />

          <span className="text-xs">
            AI results are intended for clinical support only.
          </span>
        </div>

        {!result && (
          <button
            onClick={() => void handleSubmit()}
            disabled={!file || isSubmitting}
            className={`flex items-center gap-2 text-sm font-bold px-7 py-3 rounded-2xl shadow-lg transition ${
              file && !isSubmitting
                ? "bg-[#0f2744] hover:bg-[#123961] text-white"
                : "bg-slate-200 text-slate-400 cursor-not-allowed"
            }`}
          >
            {isSubmitting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                Process Analysis
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
}