import copy
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.chart import compute_chart
from app.schemas import ChartV1Body

UTC_T = datetime(1975, 3, 12, 5, 30, tzinfo=UTC)
LAT, LON = 40.4168, -3.7038
CODES = ["no_angles", "no_houses", "no_part_of_fortune"]


@pytest.fixture(scope="module")
def unknown():
    return compute_chart(UTC_T, LAT, LON, "unknown")


@pytest.fixture(scope="module")
def exact():
    return compute_chart(UTC_T, LAT, LON, "exact")


def test_unknown_sin_angulos_ni_casas(unknown):
    b = unknown.body
    assert b["time_precision"] == "unknown"
    assert b["angles"] is None and b["houses"] == []
    assert all(x["house"] is None for x in b["bodies"])
    assert all(x["id"] != "part_of_fortune" for x in b["bodies"])
    assert len(b["bodies"]) == 13
    assert b["limitations"] == CODES


def test_unknown_sin_aspectos_a_ejes(unknown):
    for a in unknown.body["aspects"]:
        assert not ({a["a"], a["b"]} & {"asc", "mc", "part_of_fortune"})


def test_exact_conserva_todo(exact):
    b = exact.body
    assert b["time_precision"] == "exact"
    assert b["angles"] is not None and len(b["houses"]) == 12
    assert not set(CODES) & set(b["limitations"])


def test_cuerpos_comunes_identicos(exact, unknown):
    ex = {x["id"]: x for x in exact.body["bodies"]}
    for u in unknown.body["bodies"]:
        e = ex[u["id"]]
        for k in ("lon", "sign", "sign_deg", "retrograde", "speed"):
            assert u[k] == e[k]
    key = lambda a: (a["a"], a["b"], a["type"])
    common = {x["id"] for x in unknown.body["bodies"]}
    ex_asp = sorted(
        (a for a in exact.body["aspects"] if {a["a"], a["b"]} <= common), key=key
    )
    assert sorted(unknown.body["aspects"], key=key) == ex_asp


def test_approx_igual_que_exact(exact):
    ap = compute_chart(UTC_T, LAT, LON, "approx").body
    assert ap["time_precision"] == "approx"
    assert {**ap, "time_precision": "exact"} == exact.body


def _mut(base, fn):
    d = copy.deepcopy(base)
    fn(d)
    return d


def test_validador_rechaza_unknown_incoherente(unknown, exact):
    u = unknown.body
    ex = exact.body
    malos = [
        _mut(u, lambda d: d.update(angles=ex["angles"])),
        _mut(u, lambda d: d.update(houses=ex["houses"])),
        _mut(u, lambda d: d["bodies"][0].update(house=3)),
        _mut(u, lambda d: d["bodies"].append(
            next(x for x in ex["bodies"] if x["id"] == "part_of_fortune"))),
        _mut(u, lambda d: d["aspects"].append(
            {"a": "sun", "b": "asc", "type": "trine", "orb": 1.0, "applying": None})),
        _mut(u, lambda d: d.update(limitations=[])),
        _mut(ex, lambda d: d.update(angles=None)),
        _mut(ex, lambda d: d.update(houses=d["houses"][:5])),
    ]
    for m in malos:
        with pytest.raises(ValidationError):
            ChartV1Body.model_validate(m)
