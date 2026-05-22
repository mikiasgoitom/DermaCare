import { apiFetch, clearTokens, getRefreshToken, setTokens, ApiError } from "./client";

// Request Payloads
export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name?: string;
  role?: "clinician" | "clinic_admin" | "super_admin";
}

// Response Models
export interface UserInfo {
  user_id: string;
  email: string;
  full_name?: string;
  role?: string | null;
  clinic_id?: string | null;
  roles?: Array<{ role?: string | null; clinic_id?: string | null }>;
  clinic_membership?: {
    clinic_id: string;
    role?: string | null;
    status?: string | null;
    department?: string | null;
  } | null;
}

interface AuthTokensPayload {
  access_token: string;
  refresh_token: string;
  token_type: string;
  role?: string | null;
  clinic_id?: string | null;
  onboarding_state?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserInfo;
  role?: string | null;
  clinic_id?: string | null;
  onboarding_state?: string;
}

export interface UserProfile {
  user_id: string;
  email: string;
  full_name?: string;
  phone?: string | null;
  role?: string | null;
  clinic_id?: string | null;
  roles?: Array<{ role?: string | null; clinic_id?: string | null }>;
  clinic_membership?: {
    clinic_id: string;
    role?: string | null;
    status?: string | null;
    department?: string | null;
  } | null;
  status?: string | null;
  mfa_enabled?: boolean;
  last_login_at?: string | null;
  accepted_terms_at?: string | null;
  created_at?: string;
}

export interface MFASetup {
  qr_url: string;
  secret: string;
}

export interface SuccessResponse<T = null> {
  success: boolean;
  message: string;
  data: T;
  timestamp: string;
}

export interface ForgotPasswordPayload {
  email: string;
}

export interface ResetPasswordPayload {
  token: string;
  new_password: string;
}

export interface InviteAcceptPayload {
  token: string;
}

export interface ConfirmRolePayload {
  full_name?: string;
  phone?: string;
}

async function buildSessionResponse(payload: AuthTokensPayload): Promise<TokenResponse> {
  setTokens(payload.access_token, payload.refresh_token);
  const user = await getMe();

  // Prefer explicit values from the login payload, but if missing fall back to
  // the `/auth/me` response. Also prefer `clinic_membership` role when available.
  const resolvedRole = payload.role ?? user.role ?? user.clinic_membership?.role ?? user.roles?.[0]?.role ?? undefined;
  const resolvedClinicId = payload.clinic_id ?? user.clinic_id ?? user.clinic_membership?.clinic_id ?? user.roles?.[0]?.clinic_id ?? undefined;

  return {
    access_token: payload.access_token,
    refresh_token: payload.refresh_token,
    token_type: payload.token_type,
    user: {
      user_id: user.user_id,
      email: user.email,
      full_name: user.full_name,
      role: resolvedRole,
      clinic_id: resolvedClinicId,
      roles: user.roles,
      clinic_membership: user.clinic_membership,
    },
    role: resolvedRole,
    clinic_id: resolvedClinicId,
    onboarding_state: payload.onboarding_state,
  };
}

// Auth API Endpoints

/**
 * Login with email and password
 * @param data - Login credentials
 * @returns Token response with user info
 */
export const login = (data: LoginPayload): Promise<TokenResponse> =>
  apiFetch<AuthTokensPayload>("/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
  }).then(buildSessionResponse);

/**
 * Register a new user
 * @param data - Registration details
 * @returns Token response with user info
 */
export const register = (data: RegisterPayload): Promise<TokenResponse> =>
  Promise.reject(new ApiError("Registration is not available in this backend", 501));

/**
 * Logout current user
 * @returns Success response
 */
export const logout = (): Promise<SuccessResponse> =>
  (() => {
    const refreshToken = getRefreshToken();
    return apiFetch<SuccessResponse>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken ?? "" }),
    }).finally(() => {
      clearTokens();
    });
  })();

/**
 * Refresh the access token
 * @returns New token response
 */
export const refreshToken = (): Promise<TokenResponse> =>
  apiFetch<AuthTokensPayload>("/auth/refresh", {
    method: "POST",
    body: JSON.stringify({ refresh_token: getRefreshToken() ?? "" }),
  }).then(async (payload) => buildSessionResponse(payload));

/**
 * Get current user profile
 * @returns User profile information
 */
export const getMe = (): Promise<UserProfile> =>
  apiFetch("/auth/me");

export const updateProfile = (data: {
  full_name?: string;
  phone?: string;
}): Promise<SuccessResponse> =>
  apiFetch("/clinician/settings/profile", {
    method: "PATCH",
    body: JSON.stringify(data),
  });

export const getPreferences = (): Promise<Record<string, unknown>> =>
  apiFetch("/clinician/settings/preferences");

export const updatePreferences = (data: Record<string, unknown>): Promise<SuccessResponse> =>
  apiFetch("/clinician/settings/preferences", {
    method: "PATCH",
    body: JSON.stringify(data),
  });

export const getClinicianDashboardSummary = (): Promise<{
  total_analyses: number;
  pending_reviews: number;
  avg_confidence: number;
  system_uptime: string;
  recent_cases: Array<{
    id: string;
    status?: string | null;
    predicted_condition?: string | null;
    confidence_score?: number | null;
    risk_level?: string | null;
    created_at: string;
  }>;
}> => apiFetch("/clinician/dashboard/summary");

/**
 * Verify authentication token
 * @returns Success response with token validity
 */
export const verifyToken = (): Promise<UserProfile> => getMe();

export interface InvitationValidation {
  valid: boolean;
  email: string;
  role: string;
  role_label: string;
  clinic_name?: string | null;
  invited_by_name?: string | null;
  expires_at: string;
  accepted: boolean;
  expired: boolean;
  expires_in_hours: number;
}

/**
 * Validate an invitation activation token before showing the set-password form.
 */
export const validateInvitation = (token: string): Promise<InvitationValidation> =>
  apiFetch<InvitationValidation>(
    `/auth/invitations/validate?token=${encodeURIComponent(token)}`
  );

/**
 * Set password with activation token (for invited users)
 * @param data - Token, password, and confirmation
 * @returns Success response
 */
export const setPassword = (data: {
  token: string;
  password: string;
  password_confirm: string;
}): Promise<SuccessResponse> =>
  apiFetch("/auth/set-password", {
    method: "POST",
    body: JSON.stringify(data),
  });

/**
 * Setup MFA for current user
 * @returns QR code URL and secret for TOTP
 */
export const setupMFA = (): Promise<MFASetup> =>
  apiFetch<{ secret: string; otpauth_url: string }>("/auth/mfa/setup", { method: "POST" }).then(
    (payload) => ({ qr_url: payload.otpauth_url, secret: payload.secret })
  );

/**
 * Verify MFA code and enable MFA
 * @param data - Token and 6-digit TOTP code
 * @returns Success response
 */
export const verifyMFA = (data: {
  code: string;
}): Promise<SuccessResponse> =>
  apiFetch("/auth/mfa/verify", {
    method: "POST",
    body: JSON.stringify(data),
  });

export const changePassword = (data: {
  current_password: string;
  new_password: string;
}): Promise<SuccessResponse> =>
  apiFetch("/settings/security/password", {
    method: "POST",
    body: JSON.stringify(data),
  });

export const forgotPassword = (data: ForgotPasswordPayload): Promise<SuccessResponse> =>
  apiFetch("/auth/password/forgot", {
    method: "POST",
    body: JSON.stringify(data),
  });

export const resetPassword = (data: ResetPasswordPayload): Promise<SuccessResponse> =>
  apiFetch("/auth/password/reset", {
    method: "POST",
    body: JSON.stringify(data),
  });

export const acceptInvite = (data: InviteAcceptPayload): Promise<SuccessResponse> =>
  apiFetch("/auth/invites/accept", {
    method: "POST",
    body: JSON.stringify(data),
  });

export const acceptOnboardingTerms = (): Promise<SuccessResponse> =>
  apiFetch("/auth/onboarding/accept-terms", { method: "POST" });

export const confirmOnboardingRole = (
  data: ConfirmRolePayload
): Promise<SuccessResponse> =>
  apiFetch("/auth/onboarding/confirm-role", {
    method: "POST",
    body: JSON.stringify(data),
  });
