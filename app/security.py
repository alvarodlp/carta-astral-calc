"""Autenticación por clave compartida en cabecera `X-Calc-Key`."""

import hmac

from fastapi import Header, HTTPException

from app.settings import get_settings


def require_calc_key(x_calc_key: str | None = Header(default=None, alias="X-Calc-Key")) -> None:
    """Exige la clave del servicio. Sin clave configurada, siempre 401 (nunca abierto)."""
    key = get_settings().api_key
    if key is None or x_calc_key is None:
        raise HTTPException(status_code=401, detail="unauthorized")
    esperado = key.get_secret_value().encode()
    if not hmac.compare_digest(x_calc_key.encode(), esperado):
        raise HTTPException(status_code=401, detail="unauthorized")
