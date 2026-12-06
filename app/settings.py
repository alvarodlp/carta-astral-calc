"""Configuración del servicio por variables de entorno `CALC_*`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_EPH = Path(__file__).resolve().parent.parent / "data" / "eph"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CALC_")

    env: Literal["prod", "dev", "test"] = "prod"
    api_key: SecretStr | None = None
    source_url: str = ""
    eph_dir: Path = _DEFAULT_EPH
    max_body_bytes: int = 4096


@lru_cache
def get_settings() -> Settings:
    return Settings()
