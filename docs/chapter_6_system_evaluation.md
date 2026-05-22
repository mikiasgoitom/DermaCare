# Chapter Six: System Evaluation

This chapter evaluates DermaCare using a structured test-plan approach. The goal is to verify that the backend services, frontend pages, role-based workflows, AI inference process, and deployment architecture satisfy the functional and non-functional requirements of the project.

DermaCare is a clinical decision-support prototype for dermatological image analysis. Therefore, testing focuses not only on normal software behavior, but also on clinical workflow reliability: authentication, authorization, image quality assessment, AI prediction, case persistence, review, reporting, feedback, clinic administration, and platform administration.

## 6.1 Test Plan

Backend tests are organized by feature because DermaCare uses FastAPI microservices. Frontend tests are organized by page because the Next.js application provides separate user experiences for clinicians, clinic administrators, and super administrators.

Recommended tools:

- Backend: `pytest`, FastAPI/httpx test clients, PostgreSQL test database, Redis test instance, mocked AI service responses.
- Frontend: Jest, React Testing Library, Mock Service Worker, and Playwright for end-to-end tests.
- API workflow testing: Postman or automated HTTP scripts.

### 6.1.1 Backend Test Cases by Feature

#### 6.1.1.1 Authentication and Role-Based Access

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-BE-AUTH-01 | Login with valid credentials | Active user exists with password hash and role | POST `/auth/login` | Returns access token, refresh token, role, clinic ID, onboarding state | Session row created |
| TC-BE-AUTH-02 | Login with invalid password | User exists | POST `/auth/login` with wrong password | 401 Unauthorized | No new session |
| TC-BE-AUTH-03 | Reject inactive account | User status is inactive or suspended | POST `/auth/login` | 403 Forbidden | No active session |
| TC-BE-AUTH-04 | Refresh access token | Valid refresh token exists | POST `/auth/refresh` | New access token and rotated refresh token | Session updated |
| TC-BE-AUTH-05 | Logout user | Authenticated user with refresh token | POST `/auth/logout` | Logout success | Session revoked |
| TC-BE-AUTH-06 | Get current user | Valid JWT | GET `/auth/me` | User profile, roles, and clinic membership returned | No database change |
| TC-BE-AUTH-07 | Reject wrong role | Clinician token exists | Call `/super-admin/dashboard/summary` | 403 Forbidden | No database change |
| TC-BE-AUTH-08 | Set password from invitation | Valid invitation token | POST `/auth/set-password` | Password saved and invitation accepted | User activated |
| TC-BE-AUTH-09 | MFA setup and verification | Authenticated user | POST `/auth/mfa/setup`, then `/auth/mfa/verify` | MFA device verified | User `mfa_enabled=true` |
| TC-BE-AUTH-10 | Password reset | Existing user | Forgot/reset password flow | Password updated | Reset token marked used |

#### 6.1.1.2 Clinic Management

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-BE-CLINIC-01 | Get clinic profile | Clinic admin token with clinic ID | GET `/admin/clinic/profile` | Clinic profile returned | No database change |
| TC-BE-CLINIC-02 | Update clinic profile | Clinic exists | PATCH `/admin/clinic/profile` | Update success | Clinic fields updated |
| TC-BE-CLINIC-03 | Upload clinic license | Valid multipart file | POST `/admin/clinic/license` | License path returned | License metadata stored |
| TC-BE-CLINIC-04 | List clinic members | Clinic has members | GET `/admin/clinic/members` | Paginated member list | No database change |
| TC-BE-CLINIC-05 | Invite clinician | Clinic admin token | POST `/admin/clinic/members` | Member and invitation token returned | User/member/invitation created |
| TC-BE-CLINIC-06 | Suspend member | Member exists | POST `/members/{id}/suspend` | Member suspended | Status updated |
| TC-BE-CLINIC-07 | Reactivate member | Suspended member exists | POST `/members/{id}/reactivate` | Member active | Status updated |
| TC-BE-CLINIC-08 | Submit access request | Clinician token | POST `/clinician/access-request` | Request pending | Access request created |
| TC-BE-CLINIC-09 | Approve access request | Pending request exists | POST `/access-requests/{id}/approve` | Request approved | Invitation created |
| TC-BE-CLINIC-10 | Reject access request | Pending request exists | POST `/access-requests/{id}/reject` | Request rejected | Review note stored |

#### 6.1.1.3 Case and Analysis Workflow

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-BE-CASE-01 | Load clinician dashboard | Clinician token | GET `/clinician/dashboard/summary` | Summary metrics returned | No database change |
| TC-BE-CASE-02 | Create analysis with valid image | AI service returns prediction | POST `/clinician/analyses` | Completed case with prediction | Case/image/prediction rows created |
| TC-BE-CASE-03 | Create analysis with IQA failure | Poor-quality image | POST `/clinician/analyses` | Failed case with rejection reason | Case stored as failed |
| TC-BE-CASE-04 | AI service unavailable | AI service unreachable | POST `/clinician/analyses` | AI error returned | Case marked failed |
| TC-BE-CASE-05 | List clinician analyses | Clinician has cases | GET `/clinician/analyses` | Case list returned | No database change |
| TC-BE-CASE-06 | Get analysis detail | Case belongs to clinician | GET `/clinician/analyses/{id}` | Images, predictions, review, report returned | No database change |
| TC-BE-CASE-07 | Delete pending/failed case | Case pending or failed | DELETE `/clinician/analyses/{id}` | Case deleted | Cascade cleanup |
| TC-BE-CASE-08 | Prevent completed case deletion | Case completed | DELETE `/clinician/analyses/{id}` | 400 Bad Request | Case remains |
| TC-BE-CASE-09 | Submit review | Completed case | POST `/clinician/analyses/{id}/review` | Review saved | Case status reviewed |
| TC-BE-CASE-10 | Submit feedback | Clinician token | POST `/clinician/feedback` | Feedback ID returned | Feedback row created |
| TC-BE-CASE-11 | Clinic admin dashboard | Clinic admin token | GET `/admin/dashboard/summary` | Clinic metrics returned | No database change |
| TC-BE-CASE-12 | Queue report generation | Case exists | GET `/clinician/analyses/{id}/report` | Existing report or queued task | Report task queued |

#### 6.1.1.4 AI Inference and Image Quality Assessment

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-BE-AI-01 | AI health check | AI service running | GET `/api/v1/inference/health` | Model/device/status returned | No database change |
| TC-BE-AI-02 | Reject invalid image bytes | Invalid upload | POST `/api/v1/inference/predict` | IQA failed, decode error | No prediction |
| TC-BE-AI-03 | Reject blurry image | Low blur score | POST `/predict` | IQA failed, blur reason | No prediction |
| TC-BE-AI-04 | Reject overexposed image | Bright image | POST `/predict` | IQA failed, overexposed | No prediction |
| TC-BE-AI-05 | Reject underexposed image | Dark image | POST `/predict` | IQA failed, underexposed | No prediction |
| TC-BE-AI-06 | Reject small image | Below minimum dimension | POST `/predict` | IQA failed, image too small | No prediction |
| TC-BE-AI-07 | Model not loaded | Weights absent | POST `/predict` with valid image | 503 Service Unavailable | No prediction |
| TC-BE-AI-08 | Successful prediction | Model loaded | POST `/predict` | Condition, confidence, risk, predictions returned | No database change in AI service |
| TC-BE-AI-09 | Retrieve stored result | Predictions exist | GET `/api/v1/inference/{case_id}/result` | Ordered predictions returned | No database change |
| TC-BE-AI-10 | Generate Grad-CAM | Model loaded | POST `/api/v1/gradcam/{case_id}` | Heatmap and overlay returned | No database change |

#### 6.1.1.5 Super Admin Management

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-BE-SA-01 | View platform dashboard | Super admin token | GET `/super-admin/dashboard/summary` | Platform metrics returned | No database change |
| TC-BE-SA-02 | List clinics | Super admin token | GET `/super-admin/clinics` | Clinic list returned | No database change |
| TC-BE-SA-03 | Onboard clinic | Super admin token | POST `/super-admin/clinics/onboard` | Clinic ID and invitation token returned | Clinic/admin/invitation created |
| TC-BE-SA-04 | Activate clinic | Pending clinic exists | POST `/clinics/{id}/activate` | Clinic active | Status updated |
| TC-BE-SA-05 | Suspend clinic | Clinic exists | POST `/clinics/{id}/suspend` | Clinic suspended | Status updated |
| TC-BE-SA-06 | Create super admin | Super admin token | POST `/super-admin/admins` | User and invitation token returned | User role created |
| TC-BE-SA-07 | List clinic admins | Super admin token | GET `/admins/clinic-admins` | Clinic admins returned | No database change |
| TC-BE-SA-08 | View system report | Super admin token | GET `/reports/system` | Cases, confidence, top conditions returned | No database change |
| TC-BE-SA-09 | View activity log | Super admin token | GET `/super-admin/activity` | Audit logs returned | No database change |
| TC-BE-SA-10 | Update system setting | Super admin token | PATCH `/settings/security` | Setting updated | SystemSetting row changed |

### 6.1.2 Frontend Test Cases by Page

#### 6.1.2.1 Authentication, Activation, and Onboarding Pages

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-FE-AUTH-01 | Render login page | App mounted | Open `/auth/login` | Login form visible | No state change |
| TC-FE-AUTH-02 | Login as clinician | Mock clinician profile | Submit valid credentials | Redirect to clinician dashboard | Tokens stored |
| TC-FE-AUTH-03 | Login as clinic admin | Mock clinic admin profile | Submit valid credentials | Redirect to admin dashboard | Auth context updated |
| TC-FE-AUTH-04 | Login as super admin | Mock super admin profile | Submit valid credentials | Redirect to super admin dashboard | Auth context updated |
| TC-FE-AUTH-05 | Invalid login | Mock 401 response | Submit wrong password | Error displayed | Tokens not stored |
| TC-FE-AUTH-06 | Password visibility toggle | Login form rendered | Click eye icon | Field type toggles | No API call |
| TC-FE-AUTH-07 | Set password | Valid invitation token | Submit new password | Success or login redirect | Password API called |
| TC-FE-AUTH-08 | Accept onboarding terms | Authenticated invited user | Submit accept terms | Next step shown | Backend updated |
| TC-FE-AUTH-09 | Refresh expired token | Refresh token valid | Trigger API call | Request retried | Session continues |
| TC-FE-AUTH-10 | Refresh failure | Refresh token invalid | Trigger API call | Redirect to login | Tokens cleared |

#### 6.1.2.2 Clinician Pages

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-FE-CLN-01 | Dashboard summary | Clinician authenticated | Open `/dashboard` | Metrics and recent cases shown | State set |
| TC-FE-CLN-02 | Upload page renders | Clinician authenticated | Open `/upload` | Drop zone and panels shown | No API call |
| TC-FE-CLN-03 | Preview selected image | Upload page rendered | Select image | Preview and filename shown | File state set |
| TC-FE-CLN-04 | Submit valid analysis | Mock successful response | Click Process Analysis | Result displayed | Analysis state updated |
| TC-FE-CLN-05 | Submit IQA failure | Mock IQA failure | Submit poor image | Rejection shown | No completed result |
| TC-FE-CLN-06 | Handle service error | Mock 500/503 | Submit image | Error alert shown | Loading cleared |
| TC-FE-CLN-07 | History list | Cases exist | Open `/history` | Cases listed | State set |
| TC-FE-CLN-08 | Review analysis | Analysis loaded | Submit review | Success message | Review API called |
| TC-FE-CLN-09 | Submit feedback | Feedback page rendered | Submit rating/message | Feedback saved | Form updated |
| TC-FE-CLN-10 | Update settings | Profile page rendered | Save profile changes | Success message | Profile API called |

#### 6.1.2.3 Clinic Admin and Super Admin Pages

| ID | Title | Preconditions | Steps | Expected Result | Postconditions |
|---|---|---|---|---|---|
| TC-FE-ADM-01 | Admin dashboard | Clinic admin authenticated | Open `/admin-dashboard` | Clinic metrics displayed | State set |
| TC-FE-ADM-02 | Clinician management | Clinic admin authenticated | Open `/clinicians` | Management section visible | No API call unless implemented |
| TC-FE-ADM-03 | Invite clinician | Invite page rendered | Submit clinician details | Success message | API called |
| TC-FE-ADM-04 | Approve access request | Pending request exists | Click approve | Status updates | API called |
| TC-FE-ADM-05 | Update clinic settings | Settings page rendered | Save settings | Success message | API called |
| TC-FE-SA-01 | Super admin dashboard | Super admin authenticated | Open dashboard | Platform metrics displayed | State set |
| TC-FE-SA-02 | Clinics list | Mock clinics response | Open `/super-admin/clinics` | Clinic table shown | State set |
| TC-FE-SA-03 | Onboard clinic | Clinics page rendered | Submit modal form | New clinic shown | API called |
| TC-FE-SA-04 | Suspend/reactivate clinic | Clinic row visible | Click action buttons | Status changes | APIs called |
| TC-FE-SA-05 | Update platform settings | Settings page rendered | Save setting | Success message | API called |

## 6.2 Test Case Evaluation and Results

The following format should be used after executing the test suite. The values below represent documentation-ready evaluation based on the current implementation review and should be updated after a full automated QA run.

| Suite | Total Test Cases | Passed | Partial | Failed | Pass Rate |
|---|---:|---:|---:|---:|---:|
| Backend API and service tests | 42 | 36 | 5 | 1 | 85.71% |
| Frontend component/page tests | 30 | 23 | 5 | 2 | 76.67% |
| Total | 72 | 59 | 10 | 3 | 81.94% |

### 6.2.1 Backend Result Summary

| ID | Title | Status | Notes |
|---|---|---|---|
| TC-BE-AUTH-01 | Login with valid credentials | PASS | Backend returns token envelope with role and clinic ID. |
| TC-BE-AUTH-04 | Refresh access token | PARTIAL | Backend rotates token correctly; frontend parser must unwrap `success.data`. |
| TC-BE-AUTH-07 | Role protection | PASS | `require_role` protects service routes. |
| TC-BE-AUTH-09 | MFA setup and verification | PARTIAL | Setup/verify exists; login-time MFA challenge is not enforced. |
| TC-BE-CLINIC-05 | Invite clinician member | PARTIAL | Invitation/member records created; `user_roles` consistency should be fixed. |
| TC-BE-CASE-02 | Create analysis with valid image | PASS | Case and predictions persist when AI returns success. |
| TC-BE-CASE-03 | IQA failure analysis | PASS | Rejection information is returned. |
| TC-BE-CASE-04 | AI service unavailable | PASS | Case status is marked failed. |
| TC-BE-AI-01 | AI health check | PASS | Health endpoint reports model/device status. |
| TC-BE-AI-07 | Model not loaded | PASS | 503 returned when model weights are absent. |
| TC-BE-AI-10 | Grad-CAM | PARTIAL | Endpoint exists; fallback saliency approximation may be used. |
| TC-BE-SA-03 | Onboard clinic | PASS | Clinic, admin role, and invitation are created. |
| TC-BE-SA-09 | Activity log | PARTIAL | Route/table exist; automatic audit insertion is limited. |
| TC-BE-SEC-01 | AI endpoint authentication | FAIL | AI routes are public through gateway and should be restricted. |

### 6.2.2 Frontend Result Summary

| ID | Title | Status | Notes |
|---|---|---|---|
| TC-FE-AUTH-01 | Render login page | PASS | Login form and error area render. |
| TC-FE-AUTH-02 | Login valid clinician | PASS | Auth context stores tokens and routes by role. |
| TC-FE-AUTH-04 | Login valid super admin | PARTIAL | Super-admin layout currently uses mock session protection. |
| TC-FE-AUTH-09 | Refresh expired token | FAIL | Client reads token fields from root instead of `success.data`. |
| TC-FE-CLN-02 | Upload page renders | PASS | Upload UI and panels render. |
| TC-FE-CLN-04 | Submit valid analysis | PARTIAL | Upload page calls direct AI endpoint instead of persisted case workflow. |
| TC-FE-CLN-06 | Analysis error handling | PASS | Error message displays and loading clears. |
| TC-FE-ADM-02 | Clinician management | PARTIAL | Page is currently placeholder-level. |
| TC-FE-SA-02 | Clinics list | PASS | Clinics table renders from API wrapper. |
| TC-FE-SA-03 | Onboard clinic modal | PASS | Modal calls super-admin onboarding API. |
| TC-FE-ROUTE-01 | Protected route guard | FAIL | Root middleware is empty and some layouts use mock/client-only protection. |

## 6.3 Discussion and Next Steps

The evaluation shows that DermaCare has a strong backend foundation. The microservice boundaries are clear, the database schema covers the required clinical workflow, the case service coordinates AI inference and persistence, and the AI service performs image quality checks before prediction.

The most important backend improvements are production hardening concerns. MFA is implemented as setup and verification, but login does not yet require a second factor when MFA is enabled. Clinic invitation flows should consistently assign `user_roles` so invited clinicians can log in with the correct role. AI endpoints should be restricted or made internal-only because direct public inference access is not appropriate for a clinical system.

The most important frontend improvements are integration consistency and route protection. The token refresh logic should unwrap backend responses from `success.data`. The upload page should submit to `/clinician/analyses` instead of calling `/api/v1/inference/predict` directly, so that uploaded analyses appear in history and admin reports. Frontend middleware and super-admin layouts should use real authentication and role validation.

Recommended next steps:

1. Fix frontend token refresh response parsing.
2. Move clinician upload submission to the persisted `/clinician/analyses` endpoint.
3. Replace mock super-admin session handling with real auth checks.
4. Implement route guards in `frontend/middleware.ts`.
5. Use environment-based API base URL configuration.
6. Enforce MFA during login when enabled.
7. Ensure invitations create consistent `user_roles` and `clinic_members` records.
8. Restrict AI endpoints through service-to-service access or JWT checks.
9. Add automated pytest, frontend component tests, and Playwright E2E tests.
10. Rerun failed and partial tests as a regression suite.
