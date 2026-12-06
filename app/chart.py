"""Del sujeto de Kerykeion al cuerpo `chart.v1` con el perfil de cálculo propio."""

from __future__ import annotations

import importlib.metadata
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.aspects import filter_aspects
from app.dignities import dignities_for
from app.engine import ACTIVE_POINTS, ChartDataFactory, build_subject
from app.profile import (
    BODY_IDS,
    CALC_PROFILE,
    CONTRACT_BODY_ORDER,
    HOUSE_NAMES,
    HOUSE_NUMBERS,
    KERYKEION_MAX_ORBS,
    SIGN_ORDER,
    SIGNS,
)
from app.schemas import ChartV1Body

_KERY_BY_ID = {v: k for k, v in BODY_IDS.items()}
_APPLYING = {"Applying": True, "Separating": False}


@dataclass
class ComputedChart:
    body: dict[str, Any]
    chart_data: Any
    subject: Any


def _sign_of(lon: float) -> str:
    return SIGN_ORDER[int(lon % 360 // 30)]


def _angle(lon: float) -> dict[str, Any]:
    lon = lon % 360
    return {"lon": lon, "sign": _sign_of(lon), "sign_deg": lon % 30}


def _body(subject: Any, body_id: str) -> dict[str, Any]:
    p = getattr(subject, _KERY_BY_ID[body_id].lower())
    lon = float(p.abs_pos) % 360
    sign = SIGNS[p.sign]
    return {
        "id": body_id,
        "lon": lon,
        "sign": sign,
        "sign_deg": lon % 30,
        "house": HOUSE_NUMBERS.get(str(p.house)) if p.house is not None else None,
        "retrograde": bool(p.retrograde),
        "speed": None if p.speed is None else float(p.speed),
        "precision_class": str(p.precision_class),
        "dignities": dignities_for(body_id, sign),
    }


def compute_chart(utc: datetime, lat: float, lon: float) -> ComputedChart:
    subject = build_subject(utc, lat, lon)
    chart_data = ChartDataFactory.create_natal_chart_data(
        subject, active_points=ACTIVE_POINTS, active_aspects=KERYKEION_MAX_ORBS
    )
    # La MISMA lista filtrada alimenta el JSON y la rueda.
    keep = filter_aspects(list(chart_data.aspects))
    chart_data = chart_data.model_copy(update={"aspects": keep})

    bodies = [_body(subject, b) for b in CONTRACT_BODY_ORDER]
    asc = float(subject.ascendant.abs_pos) % 360
    mc = float(subject.medium_coeli.abs_pos) % 360
    angles = {
        "asc": _angle(asc),
        "mc": _angle(mc),
        "dsc": _angle(asc + 180),
        "ic": _angle(mc + 180),
    }
    houses = []
    for name in HOUSE_NAMES:
        cusp = float(getattr(subject, name.lower()).abs_pos) % 360
        houses.append(
            {
                "n": HOUSE_NUMBERS[name],
                "sign": _sign_of(cusp),
                "cusp_lon": cusp,
                "sign_deg": cusp % 30,
            }
        )
    aspects = [
        {
            "a": BODY_IDS[a.p1_name],
            "b": BODY_IDS[a.p2_name],
            "type": a.aspect,
            "orb": abs(float(a.orbit)),
            "applying": _APPLYING.get(str(a.aspect_movement)),
        }
        for a in keep
    ]
    limitations = []
    if getattr(subject, "polar_house_fallbacks", None):
        limitations.append(CALC_PROFILE["house_system_fallback"]["limitation"])

    body = {
        "schema_version": "chart.v1",
        "engine": {
            "name": "kerykeion",
            "version": importlib.metadata.version("kerykeion"),
            "ephemeris": f"libephemeris {importlib.metadata.version('libephemeris')}",
            "api": "1",
        },
        "bodies": bodies,
        "angles": angles,
        "houses": houses,
        "aspects": aspects,
        "limitations": limitations,
        "calc_profile": CALC_PROFILE,
    }
    validated = ChartV1Body.model_validate(body).model_dump(mode="json")
    return ComputedChart(body=validated, chart_data=chart_data, subject=subject)
