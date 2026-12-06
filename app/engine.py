"""Motor de cálculo: entorno sellado de libephemeris y construcción del sujeto desde UTC."""

from __future__ import annotations

import importlib.metadata
import os
import platform
from datetime import UTC, datetime
from pathlib import Path

from app.settings import get_settings


def configure_engine(eph_dir: Path) -> None:
    """Fija el entorno de libephemeris ANTES de importar kerykeion (sin red, sin escrituras).

    No se fija KERYKEION_LEB_MODE: el modo por defecto `leb` falla en vez de descargar.
    """
    os.environ["LIBEPHEMERIS_DATA_DIR"] = str(eph_dir)
    os.environ["LIBEPHEMERIS_NETWORK_POLICY"] = "sealed"
    os.environ["LIBEPHEMERIS_IERS_AUTO_DOWNLOAD"] = "0"


configure_engine(get_settings().eph_dir)

from kerykeion import AstrologicalSubjectFactory, ChartDataFactory  # noqa: F401

ACTIVE_POINTS = [
    "Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune",
    "Pluto", "Chiron", "True_North_Lunar_Node", "Mean_Lilith", "Pars_Fortunae",
    "Ascendant", "Medium_Coeli",
]  # fmt: skip
POINTS_NO_ANGLES = [
    p for p in ACTIVE_POINTS if p not in ("Ascendant", "Medium_Coeli", "Pars_Fortunae")
]
SUBJECT_NAME = "Carta natal"
NEUTRAL_CITY = "-"
NEUTRAL_NATION = "--"
_DATA_HASHES = Path(__file__).resolve().parent.parent / "data" / "eph.sha256"


class EngineSelfTestError(RuntimeError):
    """El motor no cumple las condiciones de precisión esperadas."""


def build_subject(utc: datetime, lat: float, lon: float, active_points: list[str] | None = None):
    """Construye el sujeto astrológico desde un instante UTC (Placidus, tropical)."""
    offset = utc.utcoffset()
    if offset is None or offset.total_seconds() != 0:
        raise ValueError("build_subject exige un datetime con tzinfo UTC (offset cero)")
    iso = utc.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return AstrologicalSubjectFactory.from_iso_utc_time(
        SUBJECT_NAME,
        iso,
        city=NEUTRAL_CITY,
        nation=NEUTRAL_NATION,
        tz_str="UTC",
        online=False,
        lng=lon,
        lat=lat,
        zodiac_type="Tropical",
        houses_system_identifier="P",
        active_points=active_points or ACTIVE_POINTS,
    )


def selftest() -> None:
    """Calcula una carta de referencia y exige Quirón y Sol desde LEB (no keplerianos)."""
    try:
        s = build_subject(datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC), 40.0, -3.7)
    except Exception as exc:
        raise EngineSelfTestError(f"No se pudo calcular la carta de referencia: {exc}") from exc
    chiron, sun = s.chiron, s.sun
    if chiron.source != "LEB" or chiron.precision_class == "approximate":
        raise EngineSelfTestError(
            f"Quirón no procede de LEB2 (source={chiron.source}, "
            f"precisión={chiron.precision_class}); falta base_asteroids.leb2."
        )
    if sun.source != "LEB":
        raise EngineSelfTestError(f"El Sol no procede de LEB2 (source={sun.source}).")


def engine_versions() -> dict[str, str]:
    return {
        "kerykeion": importlib.metadata.version("kerykeion"),
        "libephemeris": importlib.metadata.version("libephemeris"),
        "python": platform.python_version(),
    }


def ephemeris_data_hashes() -> dict[str, str]:
    out: dict[str, str] = {}
    for line in _DATA_HASHES.read_text().splitlines():
        parts = line.split()
        if len(parts) == 2:
            out[parts[1]] = parts[0]
    return out
