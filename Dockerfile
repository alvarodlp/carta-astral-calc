# Imagen del servicio de cálculo (AGPL). Multi-stage, usuario no root, datos verificados por hash.
# Alternativa sin red en build: tools/fetch_data.py --mirror DIR (reprovisionar desde copia local).

# --- Etapa 1: datos LEB2 verificados por SHA-256 (D-11: en build, no en runtime) ---
FROM python:3.12-slim AS data
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /eph
COPY data/eph.sha256 /eph/eph.sha256
ARG LEB_BASE_URL=https://github.com/g-battaglia/libephemeris/releases/download/data-v4
RUN curl -fsSL -o base_core.leb2 "${LEB_BASE_URL}/base_core.leb2" \
    && curl -fsSL -o base_asteroids.leb2 "${LEB_BASE_URL}/base_asteroids.leb2" \
    && sha256sum -c eph.sha256

# --- Etapa 2: dependencias de producción ---
FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PROJECT_ENVIRONMENT=/app/.venv UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

# --- Etapa final ---
FROM python:3.12-slim
RUN groupadd --gid 10001 calc \
    && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /nonexistent \
       --shell /usr/sbin/nologin calc
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY app/ /app/app/
COPY data/eph.sha256 /app/data/eph.sha256
COPY --from=data --chown=root:root /eph/base_core.leb2 /eph/base_asteroids.leb2 /data/eph/
RUN chmod 0555 /data /data/eph && chmod 0444 /data/eph/*

ENV CALC_ENV=prod \
    CALC_EPH_DIR=/data/eph \
    LIBEPHEMERIS_DATA_DIR=/data/eph \
    LIBEPHEMERIS_NETWORK_POLICY=sealed \
    LIBEPHEMERIS_IERS_AUTO_DOWNLOAD=0 \
    HOME=/nonexistent \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/app/.venv/bin:$PATH

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--no-access-log", "--proxy-headers"]
