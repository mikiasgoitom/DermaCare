"use client";

import { useEffect, useMemo, useState } from "react";
import { Lock as LucideLockIcon, Shield as LucideShieldIcon } from "lucide-react";
import { changePassword, getMe, type UserProfile } from "@/lib/api/auth";
import Section from "../../_components/section";
import Toggle from "../../_components/toggle";

export default function ProfilePage() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null);
  const [savingPassword, setSavingPassword] = useState(false);
  const [twoFA, setTwoFA] = useState(true);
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
        if (!mounted) return;
        setProfile(me);
        setTwoFA(Boolean(me.mfa_enabled));
      } catch (error) {
        if (!mounted) return;
        setProfileError(error instanceof Error ? error.message : "Failed to load profile details.");
      } finally {
        if (mounted) setLoading(false);
      }
    };

    void loadProfile();

    return () => {
      mounted = false;
    };
  }, []);

  const fullName = useMemo(() => {
    if (loading) return "Loading...";
    return profile?.full_name || "—";
  }, [loading, profile?.full_name]);

  const profId = useMemo(() => {
    if (loading) return "Loading...";
    return profile?.user_id || "—";
  }, [loading, profile?.user_id]);

  const handlePasswordReset = async () => {
    if (
      !passwordForm.currentPassword ||
      !passwordForm.newPassword ||
      !passwordForm.confirmPassword
    ) {
      setPasswordMessage("All password fields are required.");
      return;
    }

    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      setPasswordMessage("New password and confirmation do not match.");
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
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : "Failed to reset password.";
      setPasswordMessage(message);
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <Section title="Profile & Security" id="profile"
      action={<p className="text-xs text-slate-400">Manage your clinician credentials and authentication methods.</p>}>
      <div className="grid md:grid-cols-2 gap-6">
        <div className="space-y-4">
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">Account Information</p>
          {profileError && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {profileError}
            </div>
          )}
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Full Name</label>
            <input value={fullName} readOnly
              className="w-full px-4 py-3 text-sm rounded-xl border border-slate-200 bg-slate-50 text-slate-600" />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Professional ID</label>
            <input value={profId} readOnly
              className="w-full px-4 py-3 text-sm rounded-xl border border-slate-200 bg-slate-50 text-slate-500 font-mono" />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1.5">Email</label>
            <input value={loading ? "Loading..." : (profile?.email || "—")} readOnly
              className="w-full px-4 py-3 text-sm rounded-xl border border-slate-200 bg-slate-50 text-slate-600" />
          </div>
        </div>

        <div className="space-y-4">
          <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">Security Settings</p>
          <div className="w-full px-4 py-3.5 rounded-xl border border-slate-200 bg-white space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-teal-700">Reset Password</span>
              <div className="w-8 h-8 rounded-lg bg-teal-50 flex items-center justify-center text-teal-600">
                <LucideLockIcon className="w-4 h-4" />
              </div>
            </div>
            <input
              type="password"
              value={passwordForm.currentPassword}
              onChange={(event) => setPasswordForm((current) => ({ ...current, currentPassword: event.target.value }))}
              placeholder="Current password"
              className="w-full px-3 py-2.5 text-sm rounded-lg border border-slate-200 bg-white text-slate-700"
            />
            <input
              type="password"
              value={passwordForm.newPassword}
              onChange={(event) => setPasswordForm((current) => ({ ...current, newPassword: event.target.value }))}
              placeholder="New password"
              className="w-full px-3 py-2.5 text-sm rounded-lg border border-slate-200 bg-white text-slate-700"
            />
            <input
              type="password"
              value={passwordForm.confirmPassword}
              onChange={(event) => setPasswordForm((current) => ({ ...current, confirmPassword: event.target.value }))}
              placeholder="Confirm new password"
              className="w-full px-3 py-2.5 text-sm rounded-lg border border-slate-200 bg-white text-slate-700"
            />
            <button
              type="button"
              onClick={() => void handlePasswordReset()}
              disabled={savingPassword}
              className="w-full rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {savingPassword ? "Updating..." : "Update Password"}
            </button>
            {passwordMessage && <p className="text-xs text-slate-500">{passwordMessage}</p>}
          </div>
        </div>
      </div>
    </Section>
  );
}
