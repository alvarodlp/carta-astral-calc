"""Manejadores de error sin eco de datos de entrada y límite de tamaño de cuerpo."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.settings import get_settings

logger = logging.getLogger("app.errors")

_MENSAJES = {
    401: ("unauthorized", "Clave de acceso ausente o no válida"),
    404: ("not_found", "Recurso no encontrado"),
    405: ("method_not_allowed", "Método no permitido"),
    413: ("payload_too_large", "El cuerpo de la petición es demasiado grande"),
    500: ("internal_error", "Error interno del servicio de cálculo"),
}


def _error(status: int, code: str, message: str, details: list | None = None) -> JSONResponse:
    body: dict = {"code": code, "message": message}
    if details is not None:
        body["details"] = details
    return JSONResponse(status_code=status, content={"error": body})


async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Solo `loc` y `msg`: nunca `input` ni `ctx` (repetirían fecha y coordenadas).
    details = [
        {"loc": [str(p) for p in e.get("loc", ())], "msg": str(e.get("msg", ""))}
        for e in exc.errors()
    ]
    return _error(422, "validation_error", "Petición no válida", details)


async def _http_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code, message = _MENSAJES.get(exc.status_code, ("http_error", "Error en la petición"))
    return _error(exc.status_code, code, message)


async def _unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.error("Error interno no controlado (%s)", type(exc).__name__)
    return _error(500, "internal_error", "Error interno del servicio de cálculo")


@contextmanager
def calculo_sin_pii() -> Iterator[None]:
    """Convierte cualquier fallo del cálculo en un 500 sin mensaje ni contexto encadenado.

    El mensaje original (p. ej. de `KerykeionException` o de un `ValidationError` de Pydantic)
    puede llevar coordenadas o fechas; si se dejara escapar, Starlette lo relanzaría y uvicorn lo
    registraría con traza completa en `uvicorn.error` (WR-01).
    """
    try:
        yield
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 — cualquier fallo se sanea a 500
        logger.error("Fallo de cálculo (%s)", type(exc).__name__)
        raise HTTPException(status_code=500) from None


def register_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(StarletteHTTPException, _http_handler)
    app.add_exception_handler(Exception, _unhandled_handler)


class BodySizeLimitMiddleware:
    """Responde 413 si el cuerpo (declarado o leído) supera `max_body_bytes`."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = get_settings().max_body_bytes
        for name, value in scope.get("headers", []):
            if name == b"content-length":
                try:
                    if int(value) > limit:
                        await self._reject(scope, receive, send)
                        return
                except ValueError:
                    pass
        total = 0
        excedido = False

        async def limited_receive():
            nonlocal total, excedido
            message = await receive()
            if message["type"] == "http.request":
                total += len(message.get("body", b""))
                if total > limit:
                    excedido = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return message

        started = False

        async def guarded_send(message):
            nonlocal started
            if excedido and not started:
                return
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        await self.app(scope, limited_receive, guarded_send)
        if excedido and not started:
            await self._reject(scope, receive, send)

    @staticmethod
    async def _reject(scope, receive, send):
        resp = _error(*_MENSAJES_413)
        await resp(scope, receive, send)


_MENSAJES_413 = (413, "payload_too_large", _MENSAJES[413][1])
