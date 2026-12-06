from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.aspects import pair_allows
from app.chart import compute_chart
from app.profile import CALC_PROFILE
from app.schemas import NatalRequest

IDS = [
    "sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune",
    "pluto", "chiron", "true_node", "mean_lilith", "part_of_fortune",
]  # fmt: skip
D07 = {"conjunction", "opposition", "trine", "square", "sextile", "quincunx"}


@pytest.fixture(scope="module")
def madrid():
    return compute_chart(datetime(1975, 3, 12, 5, 30, tzinfo=UTC), 40.4168, -3.7038)


def test_bodies(madrid):
    b = madrid.body
    assert b["schema_version"] == "chart.v1"
    assert [x["id"] for x in b["bodies"]] == IDS
    assert b["bodies"][0]["sign"] == "pisces"
    for x in b["bodies"]:
        assert 0 <= x["lon"] < 360
        assert x["sign_deg"] == pytest.approx(x["lon"] % 30, abs=1e-9)
        assert isinstance(x["house"], int) and 1 <= x["house"] <= 12


def test_angles_and_houses(madrid):
    b = madrid.body
    a = b["angles"]
    assert set(a) == {"asc", "mc", "dsc", "ic"}
    assert a["dsc"]["lon"] == pytest.approx((a["asc"]["lon"] + 180) % 360)
    assert a["ic"]["lon"] == pytest.approx((a["mc"]["lon"] + 180) % 360)
    assert [h["n"] for h in b["houses"]] == list(range(1, 13))
    assert b["houses"][0]["cusp_lon"] == pytest.approx(a["asc"]["lon"], abs=1e-6)


def test_part_of_fortune(madrid):
    pof = next(x for x in madrid.body["bodies"] if x["id"] == "part_of_fortune")
    assert pof["speed"] is None and pof["dignities"] == []
    for asp in madrid.body["aspects"]:
        assert "part_of_fortune" not in (asp["a"], asp["b"])


def test_aspects_valid(madrid):
    assert madrid.body["aspects"]
    for asp in madrid.body["aspects"]:
        assert asp["type"] in D07
        assert asp["orb"] >= 0
        assert asp["applying"] in (True, False, None)
        assert pair_allows(asp["a"], asp["b"], asp["type"], asp["orb"])


def test_same_aspects_for_wheel(madrid):
    wheel = [(a.p1_name, a.p2_name, a.aspect) for a in madrid.chart_data.aspects]
    assert len(wheel) == len(madrid.body["aspects"])
    assert len(wheel) < 56  # el filtro propio recorta lo que pide Kerykeion


@pytest.mark.parametrize(("lat", "fallback"), [(66.4, False), (66.7, True), (-70.0, True)])
def test_polar_fallback(lat, fallback):
    c = compute_chart(datetime(1975, 3, 12, 5, 30, tzinfo=UTC), lat, -3.7)
    assert ("house_system_fallback_porphyry" in c.body["limitations"]) is fallback
    assert len(c.body["houses"]) == 12


def test_profile_and_engine(madrid):
    assert madrid.body["calc_profile"] == CALC_PROFILE
    e = madrid.body["engine"]
    assert e["name"] == "kerykeion" and e["version"] == "6.1.1"
    assert e["ephemeris"] == "libephemeris 4.1.0" and e["api"] == "1"


def ok(**kw):
    base = {"utc": "1975-03-12T05:30:00Z", "lat": 40.0, "lon": -3.0}
    base.update(kw)
    return NatalRequest(**base)


@pytest.mark.parametrize(
    "kw",
    [
        {"utc": "1975-03-12T05:30:00"},
        {"utc": "1975-03-12T05:30:00+01:00"},
        {"utc": "1849-12-31T23:59:59Z"},
        {"utc": "2150-01-01T00:00:00Z"},
        {"lat": 90.1},
        {"lat": -90.1},
        {"lon": 180.1},
        {"lon": -180.1},
        {"lat": float("nan")},
        {"lon": float("inf")},
        {"extra": 1},
    ],
)
def test_request_rejects(kw):
    with pytest.raises(ValidationError):
        ok(**kw)


@pytest.mark.parametrize(
    "u",
    [
        "1975-03-12T05:30:00Z",
        "1975-03-12T05:30:00+00:00",
        "1850-01-01T00:00:00Z",
        "2149-12-31T23:59:00Z",
    ],
)
def test_request_accepts(u):
    assert ok(utc=u).utc.utcoffset().total_seconds() == 0
