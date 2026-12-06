"""Genera tests/golden/inputs.json (venv principal, Python 3.12).

Uso: uv run python -m tools.golden.make_inputs
"""

from __future__ import annotations

import importlib.metadata
import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.chart import compute_chart  # importa app.engine antes que kerykeion
from app.engine import build_subject

OUT = Path(__file__).resolve().parent.parent.parent / "tests" / "golden" / "inputs.json"
SEED = 42
START = datetime(1850, 1, 1, tzinfo=UTC)
END = datetime(2150, 1, 1, tzinfo=UTC)
NEAR_HORIZON_DEG = 0.1


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _signed(x: float) -> float:
    """Diferencia angular con signo en (-180, 180]."""
    return ((x + 180) % 360) - 180


def _bisect(f, lo: datetime, hi: datetime, target_sign_lo: bool) -> datetime:
    """Bisección sobre segundos: f(lo) y f(hi) tienen signos distintos."""
    flo = f(lo) < 0
    while (hi - lo).total_seconds() > 1:
        mid = lo + (hi - lo) / 2
        mid = mid.replace(microsecond=0)
        if mid in (lo, hi):
            break
        if (f(mid) < 0) == flo:
            lo = mid
        else:
            hi = mid
    return hi


def _sun_off_aries(dt: datetime) -> float:
    return _signed(build_subject(dt, 40.0, 0.0).sun.abs_pos)


def _asc_off(dt: datetime, k: int) -> float:
    return _signed(build_subject(dt, 40.0, 0.0).ascendant.abs_pos - 30 * k)


def _moon_off(dt: datetime, k: int) -> float:
    return _signed(build_subject(dt, 40.0, 0.0).moon.abs_pos - 30 * k)


def _equinox_2000() -> datetime:
    lo = datetime(2000, 3, 20, 0, 0, tzinfo=UTC)
    hi = datetime(2000, 3, 21, 0, 0, tzinfo=UTC)
    return _bisect(_sun_off_aries, lo, hi, True)


def _find_asc_crossing() -> datetime:
    base = datetime(2000, 6, 1, tzinfo=UTC)
    prev = None
    for m in range(0, 24 * 60, 5):
        t = base + timedelta(minutes=m)
        a = build_subject(t, 40.0, 0.0).ascendant.abs_pos % 360
        sign = int(a // 30)
        if prev is not None and sign != prev[1]:
            k = sign
            return _bisect(lambda d, k=k: _asc_off(d, k), prev[0], t, True)
        prev = (t, sign)
    raise RuntimeError("sin cruce de signo del ASC")


def _find_moon_crossing() -> datetime:
    base = datetime(2000, 6, 1, tzinfo=UTC)
    prev = None
    for h in range(24 * 10):
        t = base + timedelta(hours=h)
        sign = int(build_subject(t, 40.0, 0.0).moon.abs_pos % 360 // 30)
        if prev is not None and sign != prev[1]:
            k = sign
            return _bisect(lambda d, k=k: _moon_off(d, k), prev[0], t, True)
        prev = (t, sign)
    raise RuntimeError("sin cruce de signo de la Luna")


def _special_cases() -> list[dict]:
    eq = _equinox_2000()
    # Sol ~0,03 grados tras 0 Aries y ~0,03 antes (29,97 Piscis).
    after = eq + timedelta(minutes=44)
    before = eq - timedelta(minutes=44)
    merc = datetime(2024, 4, 15, 12, 0, tzinfo=UTC)
    if not build_subject(merc, 40.4, -3.7).mercury.retrograde:
        raise RuntimeError("Mercurio no retrogrado en la fecha elegida")
    return [
        ("lat_66_4_placidus", datetime(1990, 6, 15, 3, 20, tzinfo=UTC), 66.4, 25.0),
        ("lat_66_7_porphyry", datetime(1990, 6, 15, 3, 20, tzinfo=UTC), 66.7, 25.0),
        ("lat_78_2_porphyry", datetime(1975, 12, 21, 10, 0, tzinfo=UTC), 78.2, 15.6),
        ("lat_minus_70_porphyry", datetime(2005, 1, 10, 22, 30, tzinfo=UTC), -70.0, -68.0),
        ("south_minus_33_9", datetime(1982, 9, 3, 14, 5, 30, tzinfo=UTC), -33.9, 18.4),
        ("start_1850_01_01", datetime(1850, 1, 1, tzinfo=UTC), 40.4, -3.7),
        ("end_2149_12_31", datetime(2149, 12, 31, 23, 59, tzinfo=UTC), 40.4, -3.7),
        ("sun_near_0_aries", after, 40.0, 0.0),
        ("sun_near_29_pisces", before, 40.0, 0.0),
        ("mercury_retrograde", merc, 40.4, -3.7),
        ("asc_cusp_sign_change", _find_asc_crossing(), 40.0, 0.0),
        ("moon_near_sign_change", _find_moon_crossing(), 40.0, 0.0),
    ]


def _random_cases() -> list[tuple]:
    rng = random.Random(SEED)
    span = int((END - START).total_seconds())
    out = []
    for i in range(50):
        t = START + timedelta(seconds=rng.randrange(span))
        out.append((f"rand_{i:02d}", t, rng.uniform(-60, 60), rng.uniform(-180, 180)))
    return out


def _case(cid: str, utc: datetime, lat: float, lon: float) -> dict:
    import libephemeris as le  # tras app.engine: entorno sellado

    utc = utc.replace(microsecond=0)
    lat, lon = round(lat, 6), round(lon, 6)
    chart = compute_chart(utc, lat, lon)
    body = chart.body
    sun = next(b for b in body["bodies"] if b["id"] == "sun")["lon"]
    asc = body["angles"]["asc"]["lon"]
    d = (sun - asc) % 360
    near = min(d, abs(d - 180), 360 - d) < NEAR_HORIZON_DEG
    jd = le.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600)
    polar = bool(body["limitations"])
    return {
        "id": cid,
        "utc": _iso(utc),
        "lat": lat,
        "lon": lon,
        "jd_ut": jd,
        "deltat": le.deltat(jd),
        "deltat_unit": "days",
        "house_system_used": "O" if polar else "P",
        "skip_pof": near,
    }


def main() -> None:
    cases = [_case(*c) for c in _special_cases() + _random_cases()]
    doc = {
        "meta": {
            "generator": "tools/golden/make_inputs.py",
            "seed": SEED,
            "kerykeion": importlib.metadata.version("kerykeion"),
            "libephemeris": importlib.metadata.version("libephemeris"),
            "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        "cases": cases,
    }
    OUT.write_text(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"{len(cases)} casos -> {OUT}")


if __name__ == "__main__":
    main()
