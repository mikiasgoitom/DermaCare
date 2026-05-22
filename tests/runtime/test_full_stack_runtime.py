from __future__ import annotations

from .conftest import login, request, require_backend_url, require_frontend_url


def test_backend_and_frontend_are_both_reachable() -> None:
    backend_url = require_backend_url()
    frontend_url = require_frontend_url()

    backend = request("GET", f"{backend_url}/health")
    frontend = request("GET", frontend_url)

    assert backend.status == 200, backend.body
    assert frontend.status == 200, frontend.body[:300]


def test_frontend_login_page_and_backend_auth_work_together() -> None:
    backend_url = require_backend_url()
    frontend_url = require_frontend_url()

    login_page = request("GET", f"{frontend_url}/auth/login")
    assert login_page.status == 200, login_page.body[:300]

    session = login(backend_url)
    me = request("GET", f"{backend_url}/auth/me", token=session["access_token"])

    assert me.status == 200, me.body
    payload = me.json()
    assert payload.get("success") is True
    assert payload.get("data", {}).get("email")
