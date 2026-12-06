"""Genera tests/golden/oracle.json con Swiss Ephemeris (SOLO en .venv-oracle, Python 3.11).

No importa nada de `app` ni de kerykeion. Uso (desde la raíz del repo):
    .venv-oracle/bin/python tools/golden/make_oracle.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import swisseph as swe

ROOT = Path(__file__).resolve().parent.parent.parent
ORACLE_DIR = ROOT / "data" / "oracle"
HASHES = ROOT / "data" / "oracle.sha256"
INPUTS = ROOT / "tests" / "golden" / "inputs.json"
OUT = ROOT / "tests" / "golden" / "oracle.json"

FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED
BODIES = {
    "sun": swe.SUN, "moon": swe.MOON, "mercury": swe.MERCURY, "venus": swe.VENUS,
    "mars": swe.MARS, "jupiter": swe.JUPITER, "saturn": swe.SATURN, "uranus": swe.URANUS,
    "neptune": swe.NEPTUNE, "pluto": swe.PLUTO,
    "chiron": 15, "true_node": 11, "mean_lilith": 12,
}  # fmt: skip


def verify_hashes() -> dict[str, str]:
    expected = {}
    for line in HASHES.read_text().splitlines():
        parts = line.split()
        if len(parts) == 2:
            expected[parts[1].lstrip("*")] = parts[0]
    if len(expected) != 3:
        sys.exit(f"{HASHES} debe tener 3 hashes")
    for name, want in expected.items():
        got = hashlib.sha256((ORACLE_DIR / name).read_bytes()).hexdigest()
        if got != want:
            sys.exit(f"Hash no coincide para {name}: {got} != {want}")
    return expected


def calc(jd: float, body: int) -> tuple[float, float]:
    xx, ret = swe.calc_ut(jd, body, FLAGS)
    if not ret & swe.FLG_SWIEPH:
        sys.exit(f"cuerpo {body} no calculado con ficheros .se1 (flags={ret})")
    return xx[0] % 360, xx[3]


def aligned(case: dict) -> dict:
    if case["deltat_unit"] != "days":
        sys.exit("unidad de ΔT inesperada")
    swe.set_delta_t_userdef(case["deltat"])
    jd, lat, lon = case["jd_ut"], case["lat"], case["lon"]
    out = {"bodies": {}}
    for name, num in BODIES.items():
        out["bodies"][name] = calc(jd, num)[0]
    cusps, ascmc = swe.houses_ex(jd, lat, lon, case["house_system_used"].encode())
    out["cusps"] = [c % 360 for c in cusps]
    out["asc"] = ascmc[0] % 360
    out["mc"] = ascmc[1] % 360
    if not case["skip_pof"]:
        sun_xx, _ = swe.calc_ut(jd, swe.SUN, FLAGS)
        alt = swe.azalt(
            jd, swe.ECL2HOR, (lon, lat, 0.0), 0.0, 10.0, (sun_xx[0], sun_xx[1], sun_xx[2])
        )[1]
        sun, moon, asc = out["bodies"]["sun"], out["bodies"]["moon"], out["asc"]
        day = alt > 0
        out["pof"] = ((asc + moon - sun) if day else (asc + sun - moon)) % 360
        out["sun_altitude"] = alt
    return out


def native(case: dict) -> dict:
    swe.set_delta_t_userdef(swe.DELTAT_AUTOMATIC)
    jd = case["jd_ut"]
    return {"sun": calc(jd, swe.SUN)[0], "moon": calc(jd, swe.MOON)[0]}


def main() -> None:
    hashes = verify_hashes()
    swe.set_ephe_path(str(ORACLE_DIR))
    inputs = json.loads(INPUTS.read_text())
    cases = [{"id": c["id"], "aligned": aligned(c), "native": native(c)} for c in inputs["cases"]]
    doc = {
        "meta": {
            "pyswisseph": swe.version,
            "se1_sha256": hashes,
            "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "delta_t_policy": "aligned=libephemeris deltat; native=swisseph automatic",
        },
        "cases": cases,
    }
    OUT.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    print(f"{len(cases)} casos -> {OUT}")


if __name__ == "__main__":
    main()
