"""Comparación del servicio con Swiss Ephemeris (oráculo con ΔT alineado). Tolerancias D-12."""

import pytest

from tests.golden.conftest import CASE_IDS, INPUTS, ORACLE, angdiff_arcsec, chart_body

pytestmark = pytest.mark.golden

TOL_PLANETS_ARCSEC = 1.0  # Sol…Plutón, incluida la Luna
TOL_POINTS_ARCSEC = 60.0  # Quirón, nodo verdadero, Lilith media
TOL_ANGLES_ARCSEC = 60.0  # cúspides, ASC, MC
TOL_POF_ARCSEC = 60.0  # Parte de la Fortuna (depende del ASC)

PLANETS = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus",
           "neptune", "pluto"]  # fmt: skip
POINTS = ["chiron", "true_node", "mean_lilith"]


def _lon(body: dict, bid: str) -> float:
    return next(b["lon"] for b in body["bodies"] if b["id"] == bid)


def _check(cid: str, what: str, got: float, want: float, tol: float) -> float:
    diff = angdiff_arcsec(got, want)
    assert diff <= tol, (
        f"[{cid}] {what}: servicio={got:.6f} oráculo={want:.6f} diff={diff:.3f}″ > {tol}″"
    )
    return diff


def residuals(cid: str) -> dict[str, float]:
    body, ora = chart_body(cid), ORACLE[cid]["aligned"]
    out = {"planets": 0.0, "points": 0.0, "angles": 0.0, "pof": 0.0}
    for b in PLANETS:
        out["planets"] = max(out["planets"], angdiff_arcsec(_lon(body, b), ora["bodies"][b]))
    for b in POINTS:
        out["points"] = max(out["points"], angdiff_arcsec(_lon(body, b), ora["bodies"][b]))
    for k in ("asc", "mc"):
        out["angles"] = max(out["angles"], angdiff_arcsec(body["angles"][k]["lon"], ora[k]))
    for h in body["houses"]:
        out["angles"] = max(out["angles"], angdiff_arcsec(h["cusp_lon"], ora["cusps"][h["n"] - 1]))
    if "pof" in ora:
        out["pof"] = angdiff_arcsec(_lon(body, "part_of_fortune"), ora["pof"])
    return out


@pytest.mark.parametrize("cid", CASE_IDS)
def test_planets_and_moon(cid):
    body, ora = chart_body(cid), ORACLE[cid]["aligned"]
    for b in PLANETS:
        _check(cid, b, _lon(body, b), ora["bodies"][b], TOL_PLANETS_ARCSEC)


@pytest.mark.parametrize("cid", CASE_IDS)
def test_points(cid):
    body, ora = chart_body(cid), ORACLE[cid]["aligned"]
    for b in POINTS:
        _check(cid, b, _lon(body, b), ora["bodies"][b], TOL_POINTS_ARCSEC)


@pytest.mark.parametrize("cid", CASE_IDS)
def test_angles_and_cusps(cid):
    body, ora = chart_body(cid), ORACLE[cid]["aligned"]
    for k in ("asc", "mc"):
        _check(cid, k, body["angles"][k]["lon"], ora[k], TOL_ANGLES_ARCSEC)
    for h in body["houses"]:
        _check(cid, f"casa {h['n']}", h["cusp_lon"], ora["cusps"][h["n"] - 1], TOL_ANGLES_ARCSEC)


@pytest.mark.parametrize("cid", CASE_IDS)
def test_part_of_fortune(cid):
    if INPUTS[cid]["skip_pof"]:
        pytest.skip("Sol a < 0,1° del horizonte: secta ambigua")
    _check(
        cid, "part_of_fortune", _lon(chart_body(cid), "part_of_fortune"),
        ORACLE[cid]["aligned"]["pof"], TOL_POF_ARCSEC,
    )  # fmt: skip


@pytest.mark.parametrize("cid", CASE_IDS)
def test_house_system_matches(cid):
    fallback = "house_system_fallback_porphyry" in chart_body(cid)["limitations"]
    assert ("O" if fallback else "P") == INPUTS[cid]["house_system_used"], cid


def test_golden_case_count():
    assert len(CASE_IDS) >= 60
    assert set(INPUTS) == set(ORACLE)


def test_golden_max_residuals_report():
    mx = {"planets": 0.0, "points": 0.0, "angles": 0.0, "pof": 0.0}
    tol = {"planets": TOL_PLANETS_ARCSEC, "points": TOL_POINTS_ARCSEC,
           "angles": TOL_ANGLES_ARCSEC, "pof": TOL_POF_ARCSEC}  # fmt: skip
    for cid in CASE_IDS:
        for k, v in residuals(cid).items():
            mx[k] = max(mx[k], v)
    print("\nResiduos máximos (″):", {k: round(v, 3) for k, v in mx.items()})
    for k, v in mx.items():
        assert v <= tol[k], f"{k}: {v:.3f}″ > {tol[k]}″"
