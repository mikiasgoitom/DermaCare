FROM python:3.13-slim AS builder

LABEL maintainer="DermaCare <devs@dermacare.example>"

ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1 \
	PIP_NO_CACHE_DIR=1

# System libs often required by OpenCV / ML libs
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
	build-essential \
	libpq-dev \
	libgl1 \
	libglib2.0-0 \
	curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY services/ai_service/requirements.txt /build/requirements.txt
RUN pip install --upgrade pip setuptools wheel \
 && pip wheel --no-cache-dir --wheel-dir /build/wheels -r /build/requirements.txt

FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1 \
	PIP_NO_CACHE_DIR=1

RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
	   libpq-dev \
	   libgl1 \
	   libglib2.0-0 \
	   curl \
	&& rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app
COPY --from=builder /build/wheels /wheels
RUN pip install --no-cache-dir /wheels/* \
 && rm -rf /wheels

COPY shared /app/shared
COPY services/ai_service/app /app/app

# Keep weight files mounted at runtime; ensure directory exists and is writable
RUN mkdir -p /app/app/ml/weights && chown -R appuser:appuser /app

USER appuser
EXPOSE 8004
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://127.0.0.1:8004/api/v1/inference/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004"]
