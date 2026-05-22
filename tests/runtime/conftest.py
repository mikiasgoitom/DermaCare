from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

import pytest


@dataclass
class HttpResponse:
    status: int
    body: str
    headers: dict[str, str]

    def json(self) -> Any:
        return json.loads(self.body)


def env_url(name: str) -> str | None:
    value = os.getenv(name, "").strip().rstrip("/")
    return value or None


def request(
    method: str,
    url: str,
    *,
    json_body: dict[str, Any] | None = None,
    token: str | None = None,
    timeout: int = 20,
) -> HttpResponse:
    data = None
    headers: dict[str, str] = {}

    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            return HttpResponse(response.status, body, dict(response.headers))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return HttpResponse(exc.code, body, dict(exc.headers))


def require_backend_url() -> str:
    url = env_url("DERMA_BACKEND_URL")
    if not url:
        pytest.skip("Set DERMA_BACKEND_URL, for example http://localhost:8080")
    return url


def require_frontend_url() -> str:
    url = env_url("DERMA_FRONTEND_URL")
    if not url:
        pytest.skip("Set DERMA_FRONTEND_URL, for example http://localhost:3000")
    return url


def login(base_url: str) -> dict[str, Any]:
    email = os.getenv("DERMA_TEST_EMAIL", "").strip()
    password = os.getenv("DERMA_TEST_PASSWORD", "").strip()

    if not email or not password:
        pytest.skip("Set DERMA_TEST_EMAIL and DERMA_TEST_PASSWORD for auth tests")

    response = request(
        "POST",
        f"{base_url}/auth/login",
        json_body={"email": email, "password": password},
    )
    assert response.status == 200, response.body

    payload = response.json()
    assert payload.get("success") is True, payload
    data = payload.get("data") or {}
    assert data.get("access_token"), payload
    assert data.get("refresh_token"), payload
    return data
