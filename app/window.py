"""Barrido de una ventana UTC (D-18): signos posibles, cambios exactos y casas visitadas."""

from __future__ import annotations

from datetime import UTC, datetime
from itertools import pairwise
from typing import Any

from app.engine import build_subject  # importar app.engine ANTES que kerykeion
from app.profile import (
    BODY_IDS,
    CALC_PROFILE,
    CONTRACT_BODY_ORDER,
    HOUSE_NUMBERS,
    PROFILE_VERSION,
    SIGN_ORDER,
    SIGNS,
)
from app.schemas import WindowV1Body

# build_subject ≈ 2,2 ms: 26 h a 60 s (≈ 3,5 s) no cabe en el tope de 3 s; los signos más
# rápidos (ASC, ~2 h/signo) no se pierden con 120 s.
STEP_SECONDS = 120
REFINE_SECONDS = 1

_KERY_BY_ID = {v: k for k, v in BODY_IDS.items()}
_BODIES = [b for b in CONTRACT_BODY_ORDER if b != "part_of_fortune"]
_CHANNELS = [*_BODIES, "asc", "mc"]


def _sign_of(lon: float) -> str:
    return SIGN_ORDER[int(float(lon) % 360 // 30)]


class _Ctx:
    """Coordenadas y caché de muestras de una llamada (sin estado global)."""

    def __init__(self, lat: float, lon: float) -> None:
        self.lat, self.lon = lat, lon
        self.cache: dict[int, Any] = {}

    def subject(self, epoch: int):
        s = self.cache.get(epoch)
        if s is None:
            s = build_subject(datetime.fromtimestamp(epoch, tz=UTC), self.lat, self.lon)
            self.cache[epoch] = s
        return s

    def sign(self, epoch: int, ch: str) -> str:
        s = self.subject(epoch)
        if ch == "asc":
            return _sign_of(s.ascendant.abs_pos)
        if ch == "mc":
            return _sign_of(s.medium_coeli.abs_pos)
        return SIGNS[getattr(s, _KERY_BY_ID[ch].lower()).sign]


def _changes(ctx: _Ctx, ch: str, lo: int, hi: int) -> list[tuple[int, str, str]]:
    a, b = ctx.sign(lo, ch), ctx.sign(hi, ch)
    if a == b:
        return []
    if hi - lo <= REFINE_SECONDS:
        return [(hi, a, b)]
    mid = (lo + hi) // 2
    return _changes(ctx, ch, lo, mid) + _changes(ctx, ch, mid, hi)


def _entry(signs0: str, changes: list[tuple[int, str, str]]) -> dict[str, Any]:
    signs = [signs0]
    for _, _, to in changes:
        if to not in signs:
            signs.append(to)
    return {
        "signs": signs,
        "changes": [
            {"utc": datetime.fromtimestamp(t, tz=UTC), "from_sign": f, "to_sign": to}
            for t, f, to in changes
        ],
    }


def compute_window(start: datetime, end: datetime, lat: float, lon: float) -> dict[str, Any]:
    t0, t1 = int(start.timestamp()), int(end.timestamp())
    ctx = _Ctx(lat, lon)
    samples = list(range(t0, t1, STEP_SECONDS))
    if not samples or samples[-1] != t1:
        samples.append(t1)

    houses: dict[str, set[int]] = {b: set() for b in _BODIES}
    fallback = False
    for t in samples:
        s = ctx.subject(t)
        fallback = fallback or bool(getattr(s, "polar_house_fallbacks", None))
        for b in _BODIES:
            h = getattr(s, _KERY_BY_ID[b].lower()).house
            n = HOUSE_NUMBERS.get(str(h)) if h is not None else None
            if n is not None:
                houses[b].add(n)

    def sweep(ch: str) -> list[tuple[int, str, str]]:
        out: list[tuple[int, str, str]] = []
        for lo, hi in pairwise(samples):
            out += _changes(ctx, ch, lo, hi)
        return out

    bodies = [
        {"id": b, **_entry(ctx.sign(t0, b), sweep(b)), "houses": sorted(houses[b])}
        for b in _BODIES
    ]
    angles = {ch: _entry(ctx.sign(t0, ch), sweep(ch)) for ch in ("asc", "mc")}
    limitations = (
        [CALC_PROFILE["house_system_fallback"]["limitation"]] if fallback else []
    )
    body = {
        "schema_version": "window.v1",
        "start_utc": datetime.fromtimestamp(t0, tz=UTC),
        "end_utc": datetime.fromtimestamp(t1, tz=UTC),
        "step_seconds": STEP_SECONDS,
        "bodies": bodies,
        "angles": angles,
        "limitations": limitations,
        "calc_profile_version": PROFILE_VERSION,
    }
    return WindowV1Body.model_validate(body).model_dump(mode="json")
