"use client";

import { useEffect, useState } from "react";
import { changePassword, getMe, type UserProfile } from "@/lib/api/auth";

type SettingsTab = "profile" | "platform";

function TabButton({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="w-full rounded-xl px-4 py-3 text-left text-sm font-semibold transition-all"
      style={{
        background: active ? "#7c3aed" : "#fff",
        color: active ? "#fff" : "#64748b",
        boxShadow: active ? "0 10px 24px rgba(124,58,237,0.18)" : "0 1px 2px rgba(15,23,42,0.04)",
      }}
    >
      {label}
    </button>
  );
}

function Card({ title, description, children }: { title: string; description?: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
      <div className="mb-4">
        <h2 className="text-base font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
          {title}
        </h2>
        {description && <p className="mt-1 text-xs text-slate-400">{description}</p>}
      </div>
      {children}
    </div>
  );
}

function Field({
  label,
  value,
  readOnly = false,
  onChange,
  type = "text",
}: {
  label: string;
  value: string;
  readOnly?: boolean;
  onChange?: (value: string) => void;
  type?: string;
}) {
  return (
    <div>
      <label className="mb-1.5 block text-xs font-semibold text-slate-500">{label}</label>
      <input
        type={type}
        value={value}
        readOnly={readOnly}
        onChange={(event) => onChange?.(event.target.value)}
        className={`w-full rounded-xl border px-4 py-3 text-sm transition-all focus:outline-none ${
          readOnly
            ? "cursor-not-allowed border-slate-200 bg-slate-100 text-slate-500"
            : "border-slate-200 bg-slate-50 text-slate-700 focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
        }`}
      />
    </div>
  );
}

export default function SuperAdminSettingsPage() {
  const [activeTab, setActiveTab] = useState<SettingsTab>("profile");
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [savingPassword, setSavingPassword] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null);
  const [toast, setToast] = useState("");
  const [passwordForm, setPasswordForm] = useState({
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });

  useEffect(() => {
    let mounted = true;

    const loadProfile = async () => {
      try {
        const me = await getMe();
        if (mounted) {
          setProfile(me);
        }
      } catch (error) {
        if (mounted) {
          setProfileError(error instanceof Error ? error.message : "Failed to load profile");
        }
      } finally {
        if (mounted) setLoading(false);
      }
    };

    void loadProfile();

    return () => {
      mounted = false;
    };
  }, []);

  const showToast = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(""), 2500);
  };

  const handlePasswordReset = async () => {
    if (
      !passwordForm.currentPassword ||
      !passwordForm.newPassword ||
      passwordForm.newPassword !== passwordForm.confirmPassword
    ) {
      setPasswordMessage("Passwords must match and cannot be empty.");
      return;
    }

    setSavingPassword(true);
    setPasswordMessage(null);

    try {
      await changePassword({
        current_password: passwordForm.currentPassword,
        new_password: passwordForm.newPassword,
      });
      setPasswordForm({ currentPassword: "", newPassword: "", confirmPassword: "" });
      setPasswordMessage("Password updated successfully.");
      showToast("Password updated successfully.");
    } catch (error: any) {
      setPasswordMessage(error?.message || "Failed to update password");
    } finally {
      setSavingPassword(false);
    }
  };

  const fullName = profile?.full_name || "Super Admin";
  const email = profile?.email || "—";
  const role = profile?.role || "super_admin";

  return (
    <div className="flex min-h-screen" style={{ fontFamily: "'DM Sans', system-ui, sans-serif", background: "#f4f7fb" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');
        @keyframes fadeUp { from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)} }
        .fade-in { animation: fadeUp 0.45s ease both; }
        @keyframes toastIn { from{transform:translateY(20px);opacity:0}to{transform:translateY(0);opacity:1} }
        .toast-anim { animation: toastIn 0.3s ease; }
      `}</style>

      <div className="flex min-h-screen flex-1 flex-col overflow-hidden">
        <main className="fade-in flex-1 overflow-auto px-8 py-7">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-slate-800" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
              Settings
            </h1>
            <p className="mt-0.5 text-sm text-slate-400">
              Super admin profile, password reset, and platform information.
            </p>
          </div>

          <div className="mb-6 grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)]">
            <div className="space-y-3 rounded-2xl border border-slate-100 bg-white p-3 shadow-sm">
              <TabButton active={activeTab === "profile"} label="Super Admin Info" onClick={() => setActiveTab("profile")} />
              <TabButton active={activeTab === "platform"} label="Platform Info" onClick={() => setActiveTab("platform")} />
            </div>

            <div className="space-y-6">
              {activeTab === "profile" && (
                <>
                  <Card title="Super Admin Info" description="Read-only identity details from your current session.">
                    {profileError && <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{profileError}</div>}
                    <div className="grid gap-4 md:grid-cols-2">
                      <Field label="Full Name" value={loading ? "Loading..." : fullName} readOnly />
                      <Field label="Email" value={loading ? "Loading..." : email} readOnly />
                      <Field label="Role" value={loading ? "Loading..." : role} readOnly />
                      <Field label="User ID" value={loading ? "Loading..." : profile?.user_id || "—"} readOnly />
                      <Field label="Phone" value={loading ? "Loading..." : profile?.phone || "—"} readOnly />
                      <Field label="Last Login" value={loading ? "Loading..." : profile?.last_login_at || "—"} readOnly />
                    </div>
                  </Card>

                  <Card title="Reset Password" description="Update the current super admin password using your existing password.">
                    <div className="grid gap-4 md:grid-cols-2">
                      <Field
                        label="Current Password"
                        value={passwordForm.currentPassword}
                        type="password"
                        onChange={(value) => setPasswordForm((current) => ({ ...current, currentPassword: value }))}
                      />
                      <Field
                        label="New Password"
                        value={passwordForm.newPassword}
                        type="password"
                        onChange={(value) => setPasswordForm((current) => ({ ...current, newPassword: value }))}
                      />
                    </div>
                    <div className="mt-4 max-w-md">
                      <Field
                        label="Confirm New Password"
                        value={passwordForm.confirmPassword}
                        type="password"
                        onChange={(value) => setPasswordForm((current) => ({ ...current, confirmPassword: value }))}
                      />
                    </div>
                    {passwordMessage && <p className="mt-4 text-sm text-slate-500">{passwordMessage}</p>}
                    <div className="mt-5 flex justify-end">
                      <button
                        type="button"
                        onClick={handlePasswordReset}
                        disabled={savingPassword}
                        className="rounded-xl bg-blue-900 px-5 py-2.5 text-sm font-bold text-white transition-all hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
                        style={{ fontFamily: "'Space Grotesk', sans-serif" }}
                      >
                        {savingPassword ? "Updating..." : "Update Password"}
                      </button>
                    </div>
                  </Card>
                </>
              )}

              {activeTab === "platform" && (
                <Card title="Platform About" description="This section keeps the global platform overview and replaces the old settings tabs.">
                  {/* Legacy platform settings intentionally commented out while the page is simplified to the requested two-tab layout. */}
                  <div className="space-y-4">
                    <div className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                      <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">Platform</p>
                      <p className="mt-1 text-sm font-semibold text-slate-700">DermaCare SaaS Platform</p>
                    </div>
                    <div className="grid gap-3 md:grid-cols-2">
                      {[
                        ["Version", "v4.2.1-prod"],
                        ["Active Region", "EU West (Ireland)"],
                        ["Compliance", "HIPAA · GDPR · CE Marked · SOC 2 Type II"],
                        ["Support Email", "platform@dermacare.health"],
                      ].map(([label, value]) => (
                        <div key={label} className="rounded-xl border border-slate-100 bg-white p-4 shadow-sm">
                          <p className="text-[10px] uppercase tracking-widest text-slate-400">{label}</p>
                          <p className="mt-1 text-sm font-semibold text-slate-700">{value}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>
              )}
            </div>
          </div>
        </main>
      </div>

      {toast && (
        <div className="toast-anim fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-xl bg-gradient-to-r from-slate-950 to-violet-700 px-5 py-3.5 text-sm font-semibold text-white shadow-xl">
          {toast}
        </div>
      )}
    </div>
  );
}
