import time
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.chart import _sign_of
from app.engine import build_subject
from app.profile import CONTRACT_BODY_ORDER, SIGNS
from app.schemas import WindowRequest, WindowV1Body
from app.window import compute_window

LAT, LON = 40.4168, -3.7038
# Hallada con un barrido previo: la Luna pasa de Piscis a Aries el 1975-03-13 ~16:18 UTC.
DIA_LUNAR = datetime(1975, 3, 13, tzinfo=UTC)


def _luna(t):
    return SIGNS[build_subject(t, LAT, LON).moon.sign]


def test_luna_cambia_de_signo_y_es_coherente_con_el_motor():
    d = compute_window(DIA_LUNAR, DIA_LUNAR + timedelta(days=1), LAT, LON)
    WindowV1Body.model_validate(d)
    moon = next(b for b in d["bodies"] if b["id"] == "moon")
    assert moon["signs"] == ["pisces", "aries"]
    assert len(moon["changes"]) == 1
    c = moon["changes"][0]
    t = datetime.fromisoformat(c["utc"])
    assert _luna(t - timedelta(seconds=60)) == c["from_sign"]
    assert _luna(t + timedelta(seconds=60)) == c["to_sign"]


def test_asc_cambia_en_ventana_de_4_horas_y_es_coherente():
    c0 = datetime(1975, 3, 12, 5, 30, tzinfo=UTC)
    d = compute_window(c0 - timedelta(hours=2), c0 + timedelta(hours=2), 40.0, -3.7)
    asc = d["angles"]["asc"]
    assert len(asc["signs"]) >= 2
    for c in asc["changes"]:
        t = datetime.fromisoformat(c["utc"])
        antes = _sign_of(build_subject(t - timedelta(seconds=60), 40.0, -3.7).ascendant.abs_pos)
        despues = _sign_of(build_subject(t + timedelta(seconds=60), 40.0, -3.7).ascendant.abs_pos)
        assert (antes, despues) == (c["from_sign"], c["to_sign"])


def test_ventana_corta_sin_cambios():
    c0 = datetime(1975, 3, 12, 5, 30, tzinfo=UTC)
    d = compute_window(c0 - timedelta(minutes=15), c0 + timedelta(minutes=15), LAT, LON)
    for b in d["bodies"]:
        assert len(b["signs"]) == 1
        assert b["changes"] == []
    assert d["angles"]["mc"]["changes"] == []


def test_orden_canonico_y_casas():
    d = compute_window(DIA_LUNAR, DIA_LUNAR + timedelta(hours=3), LAT, LON)
    ids = [b["id"] for b in d["bodies"]]
    assert ids == [b for b in CONTRACT_BODY_ORDER if b != "part_of_fortune"]
    assert len(ids) == 13
    for b in d["bodies"]:
        assert b["houses"] == sorted(set(b["houses"]))
        assert all(1 <= h <= 12 for h in b["houses"])


def test_ventana_de_26_horas_en_menos_de_3_segundos():
    t0 = time.perf_counter()
    d = compute_window(DIA_LUNAR, DIA_LUNAR + timedelta(hours=26), LAT, LON)
    assert time.perf_counter() - t0 < 3
    assert d["schema_version"] == "window.v1"


def _req(**kw):
    base = {
        "start_utc": "1975-03-12T00:00:00Z",
        "end_utc": "1975-03-12T06:00:00Z",
        "lat": LAT,
        "lon": LON,
    }
    return WindowRequest(**{**base, **kw})


def test_request_valida():
    assert _req(end_utc="1975-03-13T02:00:00Z")  # exactamente 26 h


@pytest.mark.parametrize(
    "kw",
    [
        {"end_utc": "1975-03-12T00:00:00Z"},
        {"end_utc": "1975-03-11T00:00:00Z"},
        {"end_utc": "1975-03-13T02:00:01Z"},
        {"start_utc": "1975-03-12T01:00:00+01:00"},
        {"start_utc": "1800-01-01T00:00:00Z", "end_utc": "1800-01-01T01:00:00Z"},
        {"lat": 99},
        {"extra": 1},
    ],
)
def test_request_rechaza(kw):
    with pytest.raises(ValidationError) as e:
        _req(**kw)
    assert e.value.error_count() >= 1
