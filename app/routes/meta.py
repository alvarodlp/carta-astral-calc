import importlib.metadata

from fastapi import APIRouter

from app.engine import engine_versions, ephemeris_data_hashes
from app.profile import CALC_PROFILE
from app.settings import get_settings

router = APIRouter()


def _service_version() -> str:
    try:
        return importlib.metadata.version("carta-astral-calc")
    except importlib.metadata.PackageNotFoundError:
        return "0.1.0"


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/v1/version")
def version() -> dict:
    return {
        "service": "carta-astral-calc",
        "service_version": _service_version(),
        **engine_versions(),
        "calc_profile": CALC_PROFILE,
        "ephemeris_data": ephemeris_data_hashes(),
        "license": "AGPL-3.0-or-later",
        "source_url": get_settings().source_url,
    }
