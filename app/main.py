"""Aplicación FastAPI del servicio de cálculo."""

import logging
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI

from app.engine import selftest  # importar app.engine ANTES que kerykeion
from app.errors import BodySizeLimitMiddleware, register_handlers
from app.logging_setup import configure_logging
from app.routes import meta, natal, wheel, window
from app.settings import get_settings

logger = logging.getLogger("app.main")

_DOMINIOS_FICTICIOS = (
    "invalid",
    "example",
    "example.com",
    "example.org",
    "example.net",
    "localhost",
)

_DESCRIPCION = (
    "Servicio de cálculo de cartas natales (chart.v1). Software libre bajo AGPL-3.0-or-later: "
    "el código fuente está disponible en la URL indicada en `source_url` de `GET /v1/version`."
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    key = settings.api_key.get_secret_value() if settings.api_key else ""
    if settings.env == "prod" and len(key) < 32:
        raise RuntimeError("CALC_API_KEY es obligatoria en producción (mínimo 32 caracteres)")
    if settings.env == "prod" and not source_url_valida(settings.source_url):
        # AGPL §13: /v1/version.source_url es la oferta de código fuente; no puede ser ficticia.
        raise RuntimeError(
            "CALC_SOURCE_URL es obligatoria en producción (https:// real, sin dominios .invalid)"
        )
    if settings.env != "prod" and not key:
        logger.warning("Sin CALC_API_KEY: los endpoints protegidos responderán 401")
    selftest()
    yield


def source_url_valida(url: str) -> bool:
    """URL pública del código fuente: `https://`, con host y sin marcadores de ejemplo."""
    partes = urlsplit(url.strip())
    host = (partes.hostname or "").lower()
    if partes.scheme != "https" or not host:
        return False
    return not any(host == d or host.endswith("." + d) for d in _DOMINIOS_FICTICIOS)


def create_app() -> FastAPI:
    configure_logging()
    prod = get_settings().env == "prod"
    app = FastAPI(
        title="carta-astral-calc",
        description=_DESCRIPCION,
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if prod else "/docs",
        redoc_url=None if prod else "/redoc",
        openapi_url=None if prod else "/openapi.json",
    )
    app.add_middleware(BodySizeLimitMiddleware)
    register_handlers(app)
    app.include_router(meta.router)
    app.include_router(natal.router)
    app.include_router(wheel.router)
    app.include_router(window.router)
    return app


app = create_app()
