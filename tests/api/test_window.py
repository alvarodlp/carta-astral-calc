import pytest

from app.schemas import WindowV1Body

PAYLOAD = {
    "start_utc": "1975-03-12T00:00:00Z",
    "end_utc": "1975-03-13T00:00:00Z",
    "lat": 40.4168,
    "lon": -3.7038,
}


def test_window_ok(client, auth_headers):
    r = client.post("/v1/window", json=PAYLOAD, headers=auth_headers)
    assert r.status_code == 200
    d = WindowV1Body.model_validate(r.json())
    assert d.schema_version == "window.v1"
    assert len(d.bodies) == 13
    assert d.calc_profile_version == "calc-profile.2"


def test_window_sin_clave(client):
    assert client.post("/v1/window", json=PAYLOAD).status_code == 401


@pytest.mark.parametrize(
    "cambio",
    [
        {"end_utc": "1975-03-13T02:00:01Z"},
        {"end_utc": "1975-03-12T00:00:00Z"},
        {"start_utc": "1975-03-12T01:00:00+01:00"},
        {"lat": 99},
        {"extra": 1},
    ],
)
def test_window_422_sin_eco(client, auth_headers, cambio):
    r = client.post("/v1/window", json={**PAYLOAD, **cambio}, headers=auth_headers)
    assert r.status_code == 422
    assert "40.4168" not in r.text and "1975-03-12" not in r.text


def test_window_error_interno_sin_traza(client, auth_headers, monkeypatch):
    def boom(*a, **k):
        raise ValueError("secreto 40.4168 1975-03-12")

    monkeypatch.setattr("app.routes.window.compute_window", boom)
    r = client.post("/v1/window", json=PAYLOAD, headers=auth_headers)
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    assert "40.4168" not in r.text and "Traceback" not in r.text and "1975" not in r.text
