import logging

import pytest

CASOS = [
    {"utc": "1975-03-12T05:30:00Z", "lat": 66.6000, "lon": 25.123456},
    {"utc": "1975-03-12T05:30:00Z", "lat": 40.416775, "lon": -3.703790},
]
PROHIBIDO = ["66.6", "25.1234", "40.4167", "-3.7037", "1975-03-12", "05:30"]


@pytest.mark.parametrize("payload", CASOS)
def test_logs_sin_pii(client, auth_headers, caplog, capfd, payload):
    caplog.set_level(logging.DEBUG)
    capfd.readouterr()
    assert client.post("/v1/natal", json=payload, headers=auth_headers).status_code == 200
    # un 422 y un 401 tampoco deben filtrar
    client.post("/v1/natal", json={**payload, "lat": 99}, headers=auth_headers)
    client.post("/v1/natal", json=payload)
    cap = capfd.readouterr()
    texto = "\n".join([r.getMessage() for r in caplog.records] + [cap.out, cap.err])
    for p in PROHIBIDO:
        assert p not in texto, f"El log contiene {p!r}"
