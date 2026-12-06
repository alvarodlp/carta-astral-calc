"""Configuración del servicio por variables de entorno `CALC_*`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_EPH = Path(__file__).resolve().parent.parent / "data" / "eph"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CALC_")

    env: Literal["prod", "dev", "test"] = "prod"
    api_key: SecretStr | None = None
    source_url: str = ""
    eph_dir: Path = _DEFAULT_EPH
    max_body_bytes: int = 4096

    @field_validator("api_key", mode="before")
    @classmethod
    def _clave_vacia_es_none(cls, v):
        # `CALC_API_KEY=""` (o solo espacios) equivale a no tener clave: nunca abre el servicio.
        if v is None:
            return None
        bruto = v.get_secret_value() if isinstance(v, SecretStr) else str(v)
        return None if not bruto.strip() else v


@lru_cache
def get_settings() -> Settings:
    return Settings()
