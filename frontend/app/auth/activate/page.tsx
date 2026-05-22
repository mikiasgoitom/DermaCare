"use client";

import { useState, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { setPassword, validateInvitation, type InvitationValidation } from "@/lib/api/auth";
import { Lock, EyeIcon, EyeOffIcon, Shield, Check } from "lucide-react";
import { toast } from "sonner";

function getStrength(pw: string) {
  let score = 0;
  if (pw.length >= 8) score++;
  if (pw.length >= 12) score++;
  if (/[A-Z]/.test(pw)) score++;
  if (/[0-9]/.test(pw)) score++;
  if (/[^A-Za-z0-9]/.test(pw)) score++;
  return score;
}

const STRENGTH_LABELS = ["", "Very Weak", "Weak", "Fair", "Strong", "Very Strong"];
const STRENGTH_COLORS = ["", "#ef4444", "#f97316", "#f59e0b", "#00c4a8", "#059669"];

function formatExpiryRemaining(expiresAt: string): string {
  const diffMs = new Date(expiresAt).getTime() - Date.now();
  if (diffMs <= 0) return "expired";
  const hours = Math.floor(diffMs / (1000 * 60 * 60));
  const minutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60));
  if (hours > 0) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

export default function ActivationPage() {
  const router = useRouter();
  const [token, setToken] = useState("");
  const [invite, setInvite] = useState<InvitationValidation | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loadingInvite, setLoadingInvite] = useState(true);

  const [pw, setPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [loading, setLoading] = useState(false);

  const strength = getStrength(pw);
  const pwMatch = pw === confirmPw && confirmPw.length > 0;
  const pwValid = strength >= 3 && pwMatch;
  const expiryLabel = invite ? formatExpiryRemaining(invite.expires_at) : "";

  useEffect(() => {
    const sp = new URLSearchParams(window.location.search);
    const t = sp.get("token") || "";
    setToken(t);
    if (!t) {
      setLoadError("Missing activation token. Use the link from your invitation email.");
      setLoadingInvite(false);
      return;
    }

    validateInvitation(t)
      .then((data) => {
        if (!data.valid) {
          setLoadError(
            data.accepted
              ? "This invitation has already been used."
              : data.expired
                ? "This invitation link has expired. Ask your administrator to resend it."
                : "This invitation link is not valid."
          );
        } else {
          setInvite(data);
        }
      })
      .catch((err: { message?: string }) => {
        setLoadError(err?.message || "Unable to validate invitation link.");
      })
      .finally(() => setLoadingInvite(false));
  }, []);

  const rules = useMemo(
    () => [
      { label: "At least 8 characters", ok: pw.length >= 8 },
      { label: "At least one uppercase letter", ok: /[A-Z]/.test(pw) },
      { label: "At least one number", ok: /[0-9]/.test(pw) },
      { label: "At least one special character", ok: /[^A-Za-z0-9]/.test(pw) },
      { label: "Passwords match", ok: pwMatch },
    ],
    [pw, pwMatch]
  );

  const handleSetPassword = async () => {
    if (!pwValid || !token) return;
    setLoading(true);
    try {
      await setPassword({ token, password: pw, password_confirm: confirmPw });
      toast.success("Account activated. Sign in with your new password.");
      router.push("/auth/login?activated=1");
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Failed to activate account";
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="min-h-screen flex"
      style={{ fontFamily: "'DM Sans', system-ui, sans-serif", background: "#f4f7fb" }}
    >
      <div
        className="hidden lg:flex w-2/5 flex-col justify-between p-12 relative overflow-hidden"
        style={{ background: "linear-gradient(160deg, #0b1f3a 0%, #0d2a4a 60%, #061a30 100%)" }}
      >
        <div className="relative flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-teal-400 to-cyan-600 flex items-center justify-center shadow-lg">
            <span className="text-white font-black text-sm">D</span>
          </div>
          <div>
            <p className="text-white font-bold text-base leading-none">DermaCare</p>
            <p className="text-teal-400/50 text-[9px] tracking-[0.2em] uppercase mt-0.5">Clinical Portal</p>
          </div>
        </div>

        <div className="relative space-y-6">
          <h2 className="text-3xl font-bold text-white leading-tight">
            Activate your<br />
            <span
              style={{
                background: "linear-gradient(135deg, #94d8f0, #00d4b4)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
              }}
            >
              account
            </span>
          </h2>
          <p className="text-slate-400 text-sm leading-relaxed">
            Use the secure link from your invitation email to set a password and access DermaCare.
          </p>
          <div className="flex items-start gap-3">
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5"
              style={{ background: "rgba(0,212,180,0.1)", color: "#00d4b4" }}
            >
              <Shield className="w-4 h-4" />
            </div>
            <div>
              <p className="text-white text-sm font-semibold">Secure activation</p>
              <p className="text-slate-500 text-xs mt-0.5">
                Links expire after 24 hours for your security.
              </p>
            </div>
          </div>
        </div>

        <p className="relative text-slate-600 text-xs">
          {invite && expiryLabel !== "expired" ? (
            <>
              This link expires in{" "}
              <span className="text-teal-400 font-semibold">{expiryLabel}</span>.
            </>
          ) : (
            "Invitation links expire 24 hours after they are sent."
          )}
        </p>
      </div>

      <div className="flex-1 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md">
          {loadingInvite ? (
            <div className="bg-white rounded-2xl border border-slate-100 p-10 text-center text-slate-500">
              Validating your invitation…
            </div>
          ) : loadError ? (
            <div className="bg-white rounded-2xl border border-rose-100 p-10 text-center space-y-4">
              <p className="text-rose-600 font-semibold">{loadError}</p>
              <button
                type="button"
                onClick={() => router.push("/auth/login")}
                className="text-sm text-teal-600 font-semibold hover:text-teal-700"
              >
                Back to sign in
              </button>
            </div>
          ) : invite ? (
            <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-8 space-y-5">
              <div
                className="px-4 py-3 rounded-xl border flex items-center gap-3"
                style={{ background: "#f0f6ff", borderColor: "rgba(13,36,68,0.12)" }}
              >
                <div className="w-8 h-8 rounded-full bg-[#0d2444] flex items-center justify-center text-[10px] font-bold text-white shrink-0">
                  {invite.email.charAt(0).toUpperCase()}
                </div>
                <div>
                  <p className="text-xs font-bold text-slate-700">{invite.email}</p>
                  <p className="text-[10px] text-slate-400">
                    {invite.role_label}
                    {invite.clinic_name ? ` · ${invite.clinic_name}` : ""}
                  </p>
                  <p className="text-[10px] text-slate-400">
                    DermaCare invitation{invite.clinic_name ? ` · ${invite.clinic_name}` : ""}
                  </p>
                </div>
              </div>

              <div>
                <h1 className="text-xl font-bold text-slate-800">Set your password</h1>
                <p className="text-sm text-slate-400 mt-1">
                  Choose a strong password, then confirm it to activate your account.
                </p>
              </div>

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">
                  New Password
                </label>
                <div className="flex items-center bg-slate-50 border border-slate-200 rounded-xl px-4 py-3">
                  <Lock className="w-5 h-5 text-slate-400" />
                  <input
                    type={showPw ? "text" : "password"}
                    value={pw}
                    onChange={(e) => setPw(e.target.value)}
                    placeholder="••••••••••••"
                    className="flex-1 bg-transparent outline-none text-sm text-slate-700 mx-3"
                  />
                  <button type="button" onClick={() => setShowPw(!showPw)} className="text-slate-400">
                    <EyeIcon className="w-5 h-5" />
                  </button>
                </div>
                {pw && (
                  <div className="mt-2">
                    <div className="flex gap-1 mb-1">
                      {[1, 2, 3, 4, 5].map((i) => (
                        <div
                          key={i}
                          className="flex-1 h-1 rounded-full"
                          style={{
                            background: i <= strength ? STRENGTH_COLORS[strength] : "#e2e8f0",
                          }}
                        />
                      ))}
                    </div>
                    <p className="text-[10px] font-semibold" style={{ color: STRENGTH_COLORS[strength] }}>
                      {STRENGTH_LABELS[strength]}
                    </p>
                  </div>
                )}
              </div>

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2">
                  Confirm Password
                </label>
                <div
                  className={`flex items-center border rounded-xl px-4 py-3 ${
                    confirmPw && !pwMatch ? "border-rose-300 bg-rose-50" : "bg-slate-50 border-slate-200"
                  }`}
                >
                  <Lock className="w-5 h-5 text-slate-400" />
                  <input
                    type={showConfirm ? "text" : "password"}
                    value={confirmPw}
                    onChange={(e) => setConfirmPw(e.target.value)}
                    placeholder="••••••••••••"
                    className="flex-1 bg-transparent outline-none text-sm text-slate-700 mx-3"
                  />
                  <button type="button" onClick={() => setShowConfirm(!showConfirm)} className="text-slate-400">
                    {showConfirm ? <EyeOffIcon className="w-5 h-5" /> : <EyeIcon className="w-5 h-5" />}
                  </button>
                </div>
              </div>

              <div className="space-y-1.5">
                {rules.map(({ label, ok }) => (
                  <div key={label} className="flex items-center gap-2">
                    <div
                      className={`w-4 h-4 rounded-full flex items-center justify-center ${
                        ok ? "bg-teal-500" : "bg-slate-100"
                      }`}
                    >
                      {ok && <Check className="w-3 h-3 text-white" />}
                    </div>
                    <span className={`text-xs ${ok ? "text-teal-700 font-medium" : "text-slate-400"}`}>
                      {label}
                    </span>
                  </div>
                ))}
              </div>

              <button
                type="button"
                onClick={handleSetPassword}
                disabled={!pwValid || loading}
                className="w-full py-3.5 rounded-xl font-bold text-sm text-white disabled:opacity-50"
                style={{
                  background: pwValid ? "linear-gradient(135deg, #0b1f3a, #0d3260)" : "#e2e8f0",
                  color: pwValid ? "white" : "#94a3b8",
                }}
              >
                {loading ? "Activating…" : "Activate account"}
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
