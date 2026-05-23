"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Mail, ArrowLeft, ShieldCheck } from "lucide-react";
import logo from "@/public/logo.svg";
import loginImage from "@/public/images/login.png";
import { forgotPassword } from "@/lib/api/auth";
import { toast } from "sonner";

export default function ForgotPasswordPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!email.trim()) {
      toast.error("Please enter your email address.");
      return;
    }

    setLoading(true);
    setMessage(null);

    try {
      const response = await forgotPassword({ email: email.trim() });
      setMessage(response.message || "If the email exists, a reset link has been sent.");
      toast.success("Password reset email sent.");
    } catch (error: unknown) {
      const errorMessage = error instanceof Error ? error.message : "Unable to send reset email.";
      setMessage(errorMessage);
      toast.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex" style={{ fontFamily: "'DM Sans', system-ui, sans-serif" }}>
      <div className="hidden md:flex w-1/2 relative overflow-hidden">
        <Image src={loginImage} alt="medical background" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-[#0B2A4A]/80" />
        <div className="relative z-10 flex h-full w-full flex-col justify-between p-12 text-white">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/10 backdrop-blur-sm">
              <Image src={logo} alt="DermaCare logo" />
            </div>
            <div>
              <p className="text-base font-bold leading-none">DermaCare</p>
              <p className="mt-0.5 text-[10px] uppercase tracking-[0.28em] text-cyan-200/70">Clinical Portal</p>
            </div>
          </div>

          <div className="max-w-md space-y-5">
            <h1 className="text-4xl font-bold leading-tight">
              Reset your<br />
              <span style={{ background: "linear-gradient(135deg, #94d8f0, #00d4b4)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
                password
              </span>
            </h1>
            <p className="text-sm leading-6 text-slate-300">
              Enter the email address linked to your account and we will send a secure reset link if the account exists.
            </p>
            <div className="flex items-start gap-3 rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
              <ShieldCheck className="mt-0.5 h-5 w-5 text-teal-300" />
              <div>
                <p className="text-sm font-semibold">Secure recovery</p>
                <p className="mt-0.5 text-xs text-slate-300">The link expires after a limited time for security.</p>
              </div>
            </div>
          </div>

          <button type="button" onClick={() => router.push("/auth/login")} className="flex items-center gap-2 text-left text-xs font-semibold uppercase tracking-[0.22em] text-slate-300 transition-colors hover:text-white">
            <ArrowLeft className="h-4 w-4" />
            Back to sign in
          </button>
        </div>
      </div>

      <div className="flex w-full items-center justify-center bg-[#f3f5f8] px-6 py-10 md:w-1/2">
        <div className="w-full max-w-md rounded-2xl border border-slate-100 bg-white p-8 shadow-sm">
          <div className="mb-6 text-center">
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-blue-900 shadow-md">
              <Image src={logo} alt="Logo" />
            </div>
            <h2 className="text-2xl font-semibold text-slate-800">Forgot password?</h2>
            <p className="mt-1 text-sm text-slate-500">Enter your email and we will send reset instructions.</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="mb-2 block text-xs font-semibold uppercase text-slate-500">Email</label>
              <div className="flex items-center rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 focus-within:border-blue-400">
                <Mail className="mr-2 h-4 w-4 text-slate-400" />
                <input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="name@example.com"
                  disabled={loading}
                  className="w-full bg-transparent text-sm text-slate-700 outline-none placeholder:text-slate-400 disabled:opacity-50"
                  required
                />
              </div>
            </div>

            {message && (
              <div className="rounded-xl border border-teal-100 bg-teal-50 px-4 py-3 text-sm text-teal-700">
                {message}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-900 py-3 text-sm font-medium text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <>
                  <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                  Sending...
                </>
              ) : (
                "Send reset link"
              )}
            </button>

            <button
              type="button"
              onClick={() => router.push("/auth/login")}
              className="w-full text-sm font-semibold text-slate-600 transition hover:text-slate-900"
            >
              Return to sign in
            </button>
          </form>
        </div>
      </div>
    </main>
  );
}