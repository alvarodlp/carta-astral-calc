"""Modelos Pydantic: entrada validada y cuerpo `chart.v1` (fuente del OpenAPI)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

DATE_MIN = datetime(1850, 1, 1, tzinfo=UTC)
DATE_MAX_EXCLUSIVE = datetime(2150, 1, 1, tzinfo=UTC)
WINDOW_MAX = timedelta(hours=26)

SignId = Literal[
    "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio",
    "sagittarius", "capricorn", "aquarius", "pisces",
]  # fmt: skip
BodyId = Literal[
    "sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune",
    "pluto", "chiron", "true_node", "mean_lilith", "part_of_fortune",
]  # fmt: skip
AspectType = Literal["conjunction", "opposition", "trine", "square", "sextile", "quincunx"]


TimePrecision = Literal["exact", "approx", "unknown"]
_UNKNOWN_CODES = ("no_angles", "no_houses", "no_part_of_fortune")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _check_utc(v: datetime) -> datetime:
    offset = v.utcoffset()
    if offset is None or offset.total_seconds() != 0:
        raise ValueError("La hora debe enviarse en UTC (sufijo Z)")
    if not (DATE_MIN <= v < DATE_MAX_EXCLUSIVE):
        raise ValueError("La fecha debe estar entre 1850-01-01 y 2149-12-31 (UTC)")
    return v.astimezone(UTC)


class NatalRequest(_Strict):
    utc: AwareDatetime
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    time_precision: TimePrecision = "exact"

    @field_validator("utc")
    @classmethod
    def _utc_in_range(cls, v: datetime) -> datetime:
        return _check_utc(v)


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
    time_precision: TimePrecision
    engine: Engine
    bodies: list[Body]
    angles: Angles | None
    houses: list[House]
    aspects: list[Aspect]
    limitations: list[str]
    calc_profile: dict[str, Any]

    @model_validator(mode="after")
    def _modo_coherente(self) -> ChartV1Body:
        if self.time_precision == "unknown":
            if self.angles is not None or self.houses:
                raise ValueError("modo unknown: no puede haber ángulos ni casas")
            if any(b.house is not None for b in self.bodies):
                raise ValueError("modo unknown: los cuerpos no llevan casa")
            if any(b.id == "part_of_fortune" for b in self.bodies):
                raise ValueError("modo unknown: sin Parte de la Fortuna")
            if any({a.a, a.b} & {"asc", "mc", "part_of_fortune"} for a in self.aspects):
                raise ValueError("modo unknown: sin aspectos a ángulos")
            if not set(_UNKNOWN_CODES) <= set(self.limitations):
                raise ValueError("modo unknown: faltan códigos de limitación")
        elif self.angles is None or len(self.houses) != 12:
            raise ValueError("modo con hora: se exigen ángulos y 12 casas")
        return self


ChartTheme = Literal["classic", "dark", "black-and-white"]


class WheelRequest(NatalRequest):
    """Petición de rueda SVG: mismos datos que `/v1/natal` más opciones visuales (D-14)."""

    theme: ChartTheme = "classic"
    transparent_background: bool = False


class WindowRequest(_Strict):
    """Ventana UTC a barrer (D-18): solo instantes y coordenadas, sin hora local ni lugar."""

    start_utc: AwareDatetime
    end_utc: AwareDatetime
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)

    @field_validator("start_utc", "end_utc")
    @classmethod
    def _utc_in_range(cls, v: datetime) -> datetime:
        return _check_utc(v)

    @model_validator(mode="after")
    def _ventana_valida(self) -> WindowRequest:
        if self.start_utc >= self.end_utc:
            raise ValueError("El inicio de la ventana debe ser anterior al final")
        if self.end_utc - self.start_utc > WINDOW_MAX:
            raise ValueError("La ventana no puede superar las 26 horas")
        return self


class WindowSignChange(_Strict):
    utc: AwareDatetime
    from_sign: SignId
    to_sign: SignId


class _WindowEntry(_Strict):
    signs: list[SignId] = Field(min_length=1)
    changes: list[WindowSignChange]

    @field_validator("signs")
    @classmethod
    def _sin_duplicados(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError("signs no admite duplicados")
        return v


class WindowBodyEntry(_WindowEntry):
    id: BodyId
    houses: list[int]

    @field_validator("id")
    @classmethod
    def _sin_fortuna(cls, v: str) -> str:
        if v == "part_of_fortune":
            raise ValueError("La Parte de la Fortuna no se barre")
        return v

    @field_validator("houses")
    @classmethod
    def _casas(cls, v: list[int]) -> list[int]:
        if any(not 1 <= h <= 12 for h in v) or v != sorted(set(v)):
            raise ValueError("houses: 1..12, ascendentes y sin duplicados")
        return v


class WindowAngleEntry(_WindowEntry):
    pass


class WindowAngles(_Strict):
    asc: WindowAngleEntry
    mc: WindowAngleEntry


class WindowV1Body(_Strict):
    schema_version: Literal["window.v1"]
    start_utc: AwareDatetime
    end_utc: AwareDatetime
    step_seconds: int
    bodies: list[WindowBodyEntry]
    angles: WindowAngles
    limitations: list[str]
    calc_profile_version: str
