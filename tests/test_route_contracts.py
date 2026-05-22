from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def read(relative_path: str) -> str:
    return (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")


def test_auth_service_exposes_required_routes() -> None:
    source = read("services/auth_service/app/routes/auth.py")

    for route in (
        '@router.post("/auth/login")',
        '@router.post("/auth/logout")',
        '@router.post("/auth/refresh")',
        '@router.get("/auth/me")',
        '@router.post("/auth/set-password")',
        '@router.post("/auth/mfa/setup")',
        '@router.post("/auth/mfa/verify")',
        '@router.post("/auth/password/forgot")',
        '@router.post("/auth/password/reset")',
        '@router.post("/auth/invites/accept")',
    ):
        assert route in source


def test_case_service_exposes_clinician_analysis_workflow_routes() -> None:
    source = read("services/case_service/app/routes/clinician.py")

    for route in (
        '@router.get("/dashboard/summary")',
        '@router.get("/analyses")',
        '@router.post("/analyses", status_code=201)',
        '@router.get("/analyses/{id}")',
        '@router.delete("/analyses/{id}")',
        '@router.get("/analyses/{id}/report")',
        '@router.post("/analyses/{id}/review")',
        '@router.get("/feedback")',
        '@router.post("/feedback", status_code=201)',
    ):
        assert route in source


def test_clinic_service_exposes_member_and_access_request_routes() -> None:
    source = read("services/clinic_service/app/routes/clinic_admin.py")

    for route in (
        '@router.get("/profile")',
        '@router.patch("/profile")',
        '@router.post("/license")',
        '@router.get("/members")',
        '@router.post("/members")',
        '@router.post("/members/{id}/suspend")',
        '@router.post("/members/{id}/reactivate")',
        '@router.get("/access-requests")',
        '@router.post("/access-requests/{id}/approve")',
        '@router.post("/access-requests/{id}/reject")',
        '@router.get("/settings")',
        '@router.patch("/settings")',
    ):
        assert route in source


def test_ai_service_exposes_inference_and_gradcam_routes() -> None:
    inference = read("services/ai_service/app/routes/inference.py")
    gradcam = read("services/ai_service/app/routes/gradcam.py")

    assert '@router.post("/predict")' in inference
    assert '@router.get("/{case_id}/result")' in inference
    assert '@router.get("/health")' in inference
    assert '@router.post("/{case_id}")' in gradcam


def test_super_admin_service_exposes_management_routes() -> None:
    clinics = read("services/admin_service/app/routes/clinics.py")
    admins = read("services/admin_service/app/routes/admins.py")
    reports = read("services/admin_service/app/routes/reports.py")
    settings = read("services/admin_service/app/routes/settings.py")

    assert '@router.post("/onboard", status_code=201)' in clinics
    assert '@router.post("/{id}/activate")' in clinics
    assert '@router.post("/{id}/suspend")' in clinics
    assert '@router.get("/clinic-admins")' in admins
    assert '@router.post("", status_code=201)' in admins
    assert '@router.get("/reports/system")' in reports
    assert '@router.get("/reports/fairness")' in reports
    assert '@router.get("/platform")' in settings
    assert '@router.patch("/security")' in settings
