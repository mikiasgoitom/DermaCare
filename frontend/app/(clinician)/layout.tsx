"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "./_components/sidebar";
import  Footer  from "@/components/footer";
import { ClinicianHeader } from "./_components/clinician-header";
import TopHeader from "../_components/TopHeader";
import { useAuthContext } from "@/hooks";
import { getAccessToken } from "@/lib/api/client";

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

export default function ClinicianLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { isLoading, isAuthenticated, user } = useAuthContext();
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
    if (role !== "clinician") {
      router.replace(dashboardByRole(role));
    }
  }, [isLoading, isAuthenticated, resolvedRole, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#f4f7fb]">
        <p className="text-sm text-slate-500">Loading...</p>
      </div>
    );
  }

  if (!isAuthenticated || resolvedRole !== "clinician") {
    return null;
  }

  return (
    <div className="flex flex-col min-h-screen bg-[#f4f7fb]">
      <div className="flex flex-1 min-h-0">
        <Sidebar />
        <div className="flex-1 flex flex-col min-w-0">
          {/* <TopHeader /> */}
          <ClinicianHeader />
          {children}
        </div>
      </div>
      <Footer />
    </div>
  );
}
