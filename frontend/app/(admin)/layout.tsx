"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { useRouter } from "next/navigation";
import AdminSidebar from "./_components/sidebar";
import Footer  from "@/components/footer";
import { AdminHeader } from "./_components/admin-header";
import { useAuthContext } from "@/hooks";
import { getAccessToken } from "@/lib/api/client";

const PATH_TO_NAV: Record<string, string> = {
  "/admin-dashboard": "dashboard",
  "/user-management": "users",
  "/system-reports":  "reports",
  "/admin-history":   "history",
  "/admin-settings/profile":       "settings",
  "/admin-settings/config":        "settings",
  "/admin-settings/model":         "settings",
  "/admin-settings/notifications": "settings",
  "/admin-settings/about":         "settings",
};

function getStoredRole(): string | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as { role?: string | null };
    return parsed.role ?? null;
  } catch {
    return null;
  }
}

function dashboardByRole(role: string | null | undefined): string {
  if (role === "super_admin") return "/superadmin-dashboard";
  if (role === "clinician") return "/dashboard";
  if (role === "clinic_admin" || role === "clinical_admin" || role === "administrator") return "/admin-dashboard";
  return "/auth/login";
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { isLoading, isAuthenticated, user } = useAuthContext();
  const active = PATH_TO_NAV[pathname] ?? "dashboard";
  const resolvedRole = user?.role ?? getStoredRole();

  useEffect(() => {
    if (isLoading) return;
    if (!isAuthenticated) {
      const token = getAccessToken();
      if (token) {
        router.replace(dashboardByRole(resolvedRole));
        return;
      }
      router.replace("/auth/login");
      return;
    }

    const role = resolvedRole;
    if (role !== "clinic_admin" && role !== "clinical_admin" && role !== "administrator") {
      router.replace(dashboardByRole(role));
    }
  }, [isLoading, isAuthenticated, resolvedRole, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--color-surface)]">
        <p className="text-sm text-slate-500">Loading...</p>
      </div>
    );
  }

  if (!isAuthenticated || (resolvedRole !== "clinic_admin" && resolvedRole !== "clinical_admin" && resolvedRole !== "administrator")) {
    return null;
  }

  return (
    <div className="flex flex-col min-h-screen bg-[var(--color-surface)]">
      <div className="flex flex-1 min-h-0">
        <AdminSidebar active={active} onNav={() => {}} />
        <div className="flex-1 flex flex-col min-w-0">
          <AdminHeader />
          {children}
        </div>
      </div>
      <Footer />
    </div>
  );
}
