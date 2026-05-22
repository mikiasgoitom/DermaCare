from __future__ import annotations

from .conftest import request, require_frontend_url


def test_frontend_home_page_loads() -> None:
    frontend_url = require_frontend_url()

    response = request("GET", frontend_url)

    assert response.status == 200, response.body[:300]
    assert "DermaCare" in response.body


def test_frontend_login_page_loads() -> None:
    frontend_url = require_frontend_url()

    response = request("GET", f"{frontend_url}/auth/login")

    assert response.status == 200, response.body[:300]
    assert "Sign In" in response.body or "Welcome Back" in response.body


def test_pwa_manifest_loads() -> None:
    frontend_url = require_frontend_url()

    response = request("GET", f"{frontend_url}/manifest.json")

    assert response.status == 200, response.body
    payload = response.json()
    assert payload.get("name") or payload.get("short_name")


def test_service_worker_file_loads() -> None:
    frontend_url = require_frontend_url()

    response = request("GET", f"{frontend_url}/sw.js")

    assert response.status == 200, response.body[:300]
    assert "install" in response.body.lower() or "service" in response.body.lower()
