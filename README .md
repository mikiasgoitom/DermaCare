# DermaCare — Dermatological Clinical Decision Support System

A microservice-based backend for AI-powered dermatological analysis and clinical decision support.

## Architecture

```
┌─────────────┐
│   Frontend   │ :3000
└──────┬───────┘
       │
┌──────▼───────┐
│   Gateway    │ :80  (nginx reverse proxy)
└──────┬───────┘
       │
  ┌────┼────────────┬──────────────┬──────────────┐
  │    │            │              │              │
  ▼    ▼            ▼              ▼              ▼
┌────┐┌────┐   ┌────────┐   ┌──────────┐   ┌──────────┐
│Auth││Clin│   │  Case   │   │    AI    │   │  Admin   │
│Svc ││ ic │   │ Service │   │ Service  │   │ Service  │
│8001││8002│   │  8003   │   │  8004    │   │  8005    │
└──┬─┘└──┬─┘   └────┬───┘   └────┬─────┘   └────┬─────┘
   │     │          │             │              │
   └─────┴──────────┴─────────────┴──────────────┘
                    │                    │
              ┌─────▼─────┐      ┌──────▼──────┐
              │ PostgreSQL │      │    Redis    │
              │   :5432    │      │   :6379     │
              └────────────┘      └─────────────┘
```

## Services

| Service            | Port | Description                                                 |
| ------------------ | ---- | ----------------------------------------------------------- |
| **Auth Service**   | 8001 | Authentication, JWT, MFA, invitations, onboarding           |
| **Clinic Service** | 8002 | Clinic profiles, member management, access requests         |
| **Case Service**   | 8003 | Analysis cases, AI inference integration, reviews, feedback |
| **AI Service**     | 8004 | YOLO model inference, IQA, Grad-CAM visualization           |
| **Admin Service**  | 8005 | Super admin dashboard, clinic management, audit logs        |
| **Gateway**        | 80   | Nginx reverse proxy routing                                 |
| **Flower**         | 5555 | Celery task monitoring UI                                   |

## Quick Start

### 1. Clone and navigate

```bash
cd dermdx
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your settings (defaults work for development)
```

### 3. Place YOLO model weights (optional)

Download or copy your `yolo26m.pt` weights file to:

```
services/ai_service/app/ml/weights/yolo26m.pt
```

> The AI service will start without weights but inference endpoints will return
> a 503 error until weights are provided.

### 4. Build and start

```bash
docker compose up --build
```

### 5. Run database migrations

```bash
# From the project root (inside a service container or locally with alembic installed)
cd services/auth_service
alembic upgrade head
```

Or run directly in a container:

```bash
docker compose exec auth-service alembic -c /app/../../shared/migrations/../alembic.ini upgrade head
```

### 6. Seed roles and demo users (optional)

After migrations, seed canonical roles (`clinician`, `clinic_admin`, `super_admin`) and demo accounts:

```bash
docker compose exec auth-service python -m app.seed
```

Demo clinician login: `clinician@hospital.et` / `Clinician123!` (linked to the demo clinic via `user_roles.clinic_id` and `clinic_members.role_id`).
```

## API Gateway Routing

| Path Pattern                | Upstream Service      |
| --------------------------- | --------------------- |
| `/auth/*`                   | Auth Service (8001)   |
| `/notifications*`           | Auth Service (8001)   |
| `/admin/clinic/*`           | Clinic Service (8002) |
| `/clinician/access-request` | Clinic Service (8002) |
| `/clinician/*`              | Case Service (8003)   |
| `/admin/analyses`           | Case Service (8003)   |
| `/admin/dashboard`          | Case Service (8003)   |
| `/admin/reports`            | Case Service (8003)   |
| `/api/v1/*`                 | AI Service (8004)     |
| `/super-admin/*`            | Admin Service (8005)  |

## Environment Variables

| Variable                      | Default                                                      | Description                       |
| ----------------------------- | ------------------------------------------------------------ | --------------------------------- |
| `DATABASE_URL`                | `postgresql+asyncpg://dermacare:dermacare@db:5432/dermacare` | PostgreSQL connection string      |
| `REDIS_URL`                   | `redis://redis:6379/0`                                       | Redis broker URL                  |
| `JWT_SECRET`                  | `change-this-to-a-secure-random-secret`                      | JWT signing secret                |
| `JWT_ALGORITHM`               | `HS256`                                                      | JWT algorithm                     |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15`                                                         | Access token TTL                  |
| `REFRESH_TOKEN_EXPIRE_DAYS`   | `7`                                                          | Refresh token TTL                 |
| `YOLO_WEIGHTS_PATH`           | `/app/app/ml/weights/yolo26m.pt`                             | Path to YOLO model weights        |
| `IQA_BLUR_THRESHOLD`          | `100.0`                                                      | Image quality blur threshold      |
| `IQA_MIN_BRIGHTNESS`          | `30`                                                         | Minimum brightness for IQA        |
| `IQA_MAX_BRIGHTNESS`          | `220`                                                        | Maximum brightness for IQA        |
| `IQA_MIN_DIMENSION`           | `224`                                                        | Minimum image dimension in pixels |

## API Response Format

### Success

```json
{ "success": true, "data": { ... } }
```

### Paginated Lists

```json
{
  "success": true,
  "data": [...],
  "meta": { "page": 1, "limit": 20, "total": 100 }
}
```

### Errors

```json
{
  "success": false,
  "error": { "code": "NOT_FOUND", "message": "Case not found" }
}
```

## Adding a New Service

1. Create `services/new_service/` with the same structure as existing services:
   - `app/main.py` — FastAPI entrypoint
   - `app/models.py` — SQLAlchemy models (import `Base` from `shared.db`)
   - `app/routes/` — Route handlers
   - `app/config.py` — Pydantic settings
   - `app/tasks.py` — Celery tasks (if needed)
   - `Dockerfile`
   - `requirements.txt`
   - `alembic.ini`

2. Import models in `shared/migrations/env.py`:

   ```python
   from services.new_service.app.models import *  # noqa
   ```

3. Add the service to `docker-compose.yml`

4. Add routing rules to `gateway/nginx.conf`

5. Generate and run migrations:
   ```bash
   alembic revision --autogenerate -m "Add new_service tables"
   alembic upgrade head
   ```

## Tech Stack

- **Framework**: FastAPI (Python 3.11)
- **Database**: PostgreSQL 16 with SQLAlchemy async
- **Cache/Broker**: Redis 7
- **Task Queue**: Celery with Flower monitoring
- **ML**: PyTorch, Ultralytics YOLO, OpenCV
- **Auth**: JWT with bcrypt password hashing, TOTP MFA
- **Gateway**: Nginx reverse proxy
- **Container**: Docker Compose

## License

Proprietary — All rights reserved.
