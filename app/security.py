"""Autenticación por clave compartida en cabecera `X-Calc-Key`."""

import hmac

from fastapi import Header, HTTPException

from app.settings import get_settings


def require_calc_key(x_calc_key: str | None = Header(default=None, alias="X-Calc-Key")) -> None:
    """Exige la clave del servicio. Sin clave configurada, siempre 401 (nunca abierto)."""
    key = get_settings().api_key
    secreto = key.get_secret_value() if key is not None else ""
    # Una clave configurada vacía nunca autentica (ni siquiera con la cabecera vacía).
    if not secreto or not x_calc_key:
        raise HTTPException(status_code=401, detail="unauthorized")
    if not hmac.compare_digest(x_calc_key.encode(), secreto.encode()):
        raise HTTPException(status_code=401, detail="unauthorized")
