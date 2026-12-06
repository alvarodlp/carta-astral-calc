"""Modelos Pydantic: entrada validada y cuerpo `chart.v1` (fuente del OpenAPI)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

DATE_MIN = datetime(1850, 1, 1, tzinfo=UTC)
DATE_MAX_EXCLUSIVE = datetime(2150, 1, 1, tzinfo=UTC)

SignId = Literal[
    "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio",
    "sagittarius", "capricorn", "aquarius", "pisces",
]  # fmt: skip
BodyId = Literal[
    "sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune",
    "pluto", "chiron", "true_node", "mean_lilith", "part_of_fortune",
]  # fmt: skip
AspectType = Literal["conjunction", "opposition", "trine", "square", "sextile", "quincunx"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NatalRequest(_Strict):
    utc: AwareDatetime
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)

    @field_validator("utc")
    @classmethod
    def _utc_in_range(cls, v: datetime) -> datetime:
        offset = v.utcoffset()
        if offset is None or offset.total_seconds() != 0:
            raise ValueError("La hora debe enviarse en UTC (sufijo Z)")
        if not (DATE_MIN <= v < DATE_MAX_EXCLUSIVE):
            raise ValueError("La fecha debe estar entre 1850-01-01 y 2149-12-31 (UTC)")
        return v.astimezone(UTC)


class Dignity(_Strict):
    type: Literal["domicile", "exaltation", "detriment", "fall"]
    tradition: Literal["traditional", "modern_coruler"]


class Body(_Strict):
    id: BodyId
    lon: float
    sign: SignId
    sign_deg: float
    house: int | None = Field(ge=1, le=12)
    retrograde: bool
    speed: float | None
    precision_class: str
    dignities: list[Dignity]


class AnglePoint(_Strict):
    lon: float
    sign: SignId
    sign_deg: float


class Angles(_Strict):
    asc: AnglePoint
    mc: AnglePoint
    dsc: AnglePoint
    ic: AnglePoint


class House(_Strict):
    n: int = Field(ge=1, le=12)
    sign: SignId
    cusp_lon: float
    sign_deg: float


class Aspect(_Strict):
    a: str
    b: str
    type: AspectType
    orb: float = Field(ge=0)
    applying: bool | None


class Engine(_Strict):
    name: str
    version: str
    ephemeris: str
    api: str


class ChartV1Body(_Strict):
    schema_version: Literal["chart.v1"]
    engine: Engine
    bodies: list[Body]
    angles: Angles
    houses: list[House]
    aspects: list[Aspect]
    limitations: list[str]
    calc_profile: dict[str, Any]


ChartTheme = Literal["classic", "dark", "black-and-white"]


class WheelRequest(NatalRequest):
    """Petición de rueda SVG: mismos datos que `/v1/natal` más opciones visuales (D-14)."""

    theme: ChartTheme = "classic"
    transparent_background: bool = False
