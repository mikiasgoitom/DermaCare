from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def read(relative_path: str) -> str:
    return (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")


def test_frontend_api_client_unwraps_standard_data_envelope() -> None:
    source = read("frontend/lib/api/client.ts")

    assert '"data" in payload' in source
    assert "return (payload as ApiEnvelope<T>).data as T;" in source


def test_frontend_auth_wrapper_builds_session_from_me_endpoint() -> None:
    source = read("frontend/lib/api/auth.ts")

    assert "async function buildSessionResponse" in source
    assert "const user = await getMe();" in source
    assert 'apiFetch<AuthTokensPayload>("/auth/login"' in source


def test_frontend_exposes_persisted_analysis_api_wrapper() -> None:
    source = read("frontend/lib/api/analyses.ts")

    assert "export const submitAnalysis" in source
    assert '"/clinician/analyses"' in source
    assert 'normalized.append("image", value)' in source


def test_frontend_upload_page_currently_uses_direct_ai_prediction() -> None:
    source = read("frontend/app/(clinician)/upload/page.tsx")

    assert 'from "@/lib/api/ai"' in source
    assert "predictImage(file)" in source


def test_frontend_middleware_exists_for_future_route_protection() -> None:
    source = read("frontend/middleware.ts")

    assert "export default function middleware" in source
