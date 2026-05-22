# DermaCare Testing Guide

This guide explains how to produce real test results for Chapter 6.

The current repository contains two kinds of tests:

1. Static/local tests that inspect code, routes, documentation, and AI IQA logic.
2. Runtime smoke tests that should be run on machines where the backend, frontend, or both are already running.

## 1. Local Project Tests

Run these from the project root:

```powershell
cd D:\DermaDx\DermaCare
python -m pytest
```

These tests do not require Docker, backend services, or frontend dev server. They verify:

- AI image quality assessment logic
- Gateway route contracts
- Backend route definitions
- Frontend API wrapper contracts
- Chapter 6 Markdown documentation completeness

## 2. Backend Runtime Tests

Share these files with the friend whose backend is running:

- `pytest.ini`
- `tests/runtime/conftest.py`
- `tests/runtime/test_backend_runtime.py`

Command:

```powershell
cd D:\DermaDx\DermaCare
$env:DERMA_BACKEND_URL="http://localhost:8080"
$env:DERMA_TEST_EMAIL="superadmin@dermacare.com"
$env:DERMA_TEST_PASSWORD="ChangeMe123!"
python -m pytest tests/runtime/test_backend_runtime.py
```

If the backend is running on another host or gateway port, replace `DERMA_BACKEND_URL`.

Example:

```powershell
$env:DERMA_BACKEND_URL="http://16.170.250.64:8080"
```

These tests check:

- Gateway `/health`
- OpenAPI docs JSON endpoints
- AI inference health endpoint
- Login with provided credentials
- `/auth/me` with returned access token
- Role-specific dashboard access based on the logged-in user role

## 3. Frontend Runtime Tests

Share these files with the friend whose frontend is running:

- `pytest.ini`
- `tests/runtime/conftest.py`
- `tests/runtime/test_frontend_runtime.py`

Command:

```powershell
cd D:\DermaDx\DermaCare
$env:DERMA_FRONTEND_URL="http://localhost:3000"
python -m pytest tests/runtime/test_frontend_runtime.py
```

These tests check:

- Frontend home page loads
- Login page loads
- PWA manifest is available
- Service worker file is available

## 4. Full-Stack Runtime Tests

Run this on a machine where both backend and frontend are running:

Share these files:

- `pytest.ini`
- `tests/runtime/conftest.py`
- `tests/runtime/test_full_stack_runtime.py`

Command:

```powershell
cd D:\DermaDx\DermaCare
$env:DERMA_BACKEND_URL="http://localhost:8080"
$env:DERMA_FRONTEND_URL="http://localhost:3000"
$env:DERMA_TEST_EMAIL="superadmin@dermacare.com"
$env:DERMA_TEST_PASSWORD="ChangeMe123!"
python -m pytest tests/runtime/test_full_stack_runtime.py
```

These tests check both sides together:

- Backend gateway is healthy
- Frontend is reachable
- Frontend login page is reachable
- Backend login works
- Backend `/auth/me` works with the issued token

## 5. How to Use Results in Chapter 6

After your friends run the commands, ask them to send:

```text
Command used:
Backend URL:
Frontend URL:
Test output:
```

Example result:

```text
7 passed in 2.41s
```

Then update Chapter 6 tables:

- Passed = tests that passed
- Failed = tests that failed
- Partial = tests that pass in one layer but reveal an integration issue

If a test fails, copy the failure message into the Notes column.

## 6. Do We Need Both Backend and Frontend Running?

Yes, for full-stack validation.

Backend-only tests prove that APIs, authentication, gateway routing, and service health work.

Frontend-only tests prove that the UI server, pages, manifest, and static assets load.

Full-stack tests prove that the deployed frontend and backend are reachable together and that real authentication works against the running backend.

For deeper UI testing, the next step is Playwright, which can open the browser, type into the login form, click buttons, and verify dashboard redirects.
