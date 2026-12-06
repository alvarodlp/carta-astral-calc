import json

import pytest

PAYLOAD = {"utc": "1975-03-12T05:30:00Z", "lat": 40.4168, "lon": -3.7038}


def test_natal_ok(client, auth_headers):
    r = client.post("/v1/natal", json=PAYLOAD, headers=auth_headers)
    assert r.status_code == 200
    d = r.json()
    assert d["schema_version"] == "chart.v1"
    assert len(d["bodies"]) == 14
    assert len(d["houses"]) == 12
    assert d["calc_profile"]["version"] == "calc-profile.2"
    assert d["time_precision"] == "exact"
    assert d["engine"]["version"] == "6.1.1"


def test_health_y_version_sin_clave(client):
    assert client.get("/health").json() == {"status": "ok"}
    r = client.get("/v1/version")
    assert r.status_code == 200
    for k in ("service", "service_version", "kerykeion", "libephemeris", "python",
              "calc_profile", "ephemeris_data", "license", "source_url"):
        assert k in r.json()


def test_error_interno_sin_traza(client, auth_headers, monkeypatch):
    def boom(*a, **k):
        raise ValueError("secreto 40.4168")

    monkeypatch.setattr("app.routes.natal.compute_chart", boom)
    r = client.post("/v1/natal", json=PAYLOAD, headers=auth_headers)
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    assert "40.4168" not in r.text and "Traceback" not in r.text


def test_cuerpo_demasiado_grande(client, auth_headers):
    big = {**PAYLOAD, "x": "a" * 5000}
    r = client.post("/v1/natal", content=json.dumps(big), headers=auth_headers)
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "payload_too_large"


@pytest.mark.parametrize("path", ["/v1/natal"])
def test_metodo_no_permitido(client, path):
    assert client.get(path).status_code == 405
