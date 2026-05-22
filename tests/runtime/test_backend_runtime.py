from __future__ import annotations

from .conftest import login, request, require_backend_url


def test_gateway_health() -> None:
    base_url = require_backend_url()

    response = request("GET", f"{base_url}/health")

    assert response.status == 200
    assert "ok" in response.body.lower()


def test_service_openapi_documents_are_reachable() -> None:
    base_url = require_backend_url()

    for service in ("auth", "clinic", "case", "ai", "admin"):
        response = request("GET", f"{base_url}/openapi/{service}.json")

        assert response.status == 200, f"{service}: {response.body[:300]}"
        payload = response.json()
        assert "openapi" in payload
        assert "paths" in payload


def test_ai_inference_health_is_reachable() -> None:
    base_url = require_backend_url()

    response = request("GET", f"{base_url}/api/v1/inference/health")

    assert response.status == 200, response.body
    payload = response.json()
    assert payload["status"] == "ok"
    assert "model_loaded" in payload
    assert "device" in payload


def test_login_and_me_endpoint() -> None:
    base_url = require_backend_url()
    session = login(base_url)

    response = request("GET", f"{base_url}/auth/me", token=session["access_token"])

    assert response.status == 200, response.body
    payload = response.json()
    assert payload.get("success") is True
    assert payload.get("data", {}).get("email")


def test_role_specific_dashboard_for_logged_in_user() -> None:
    base_url = require_backend_url()
    session = login(base_url)
    role = session.get("role")

    dashboard_by_role = {
        "super_admin": "/super-admin/dashboard/summary",
        "clinic_admin": "/admin/dashboard/summary",
        "clinician": "/clinician/dashboard/summary",
    }

    path = dashboard_by_role.get(role)
    assert path, f"Unsupported or missing role in login response: {role!r}"

    response = request("GET", f"{base_url}{path}", token=session["access_token"])

    assert response.status == 200, response.body
    payload = response.json()
    assert payload.get("success") is True
    assert isinstance(payload.get("data"), dict)
