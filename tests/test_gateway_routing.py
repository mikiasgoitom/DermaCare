from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
NGINX_CONF = PROJECT_ROOT / "gateway" / "nginx.conf"


def test_gateway_routes_core_services() -> None:
    config = NGINX_CONF.read_text(encoding="utf-8")

    expected_routes = {
        "location /auth/": "proxy_pass http://auth;",
        "location /notifications": "proxy_pass http://auth;",
        "location /admin/clinic/": "proxy_pass http://clinic;",
        "location /clinician/access-request": "proxy_pass http://clinic;",
        "location /clinician/": "proxy_pass http://case;",
        "location /admin/analyses": "proxy_pass http://case;",
        "location /admin/dashboard": "proxy_pass http://case;",
        "location /admin/reports": "proxy_pass http://case;",
        "location /api/v1/": "proxy_pass http://ai;",
        "location /super-admin/": "proxy_pass http://admin_svc;",
    }

    for location, upstream in expected_routes.items():
        assert location in config
        assert upstream in config


def test_gateway_exposes_service_docs() -> None:
    config = NGINX_CONF.read_text(encoding="utf-8")

    for service in ("auth", "clinic", "case", "ai", "admin"):
        assert f"location /docs/{service}" in config
        assert f"location /openapi/{service}.json" in config
