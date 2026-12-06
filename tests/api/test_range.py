import pytest

BASE = {"utc": "1975-03-12T05:30:00Z", "lat": 40.4168, "lon": -3.7038}


def _post(client, headers, **over):
    return client.post("/v1/natal", json={**BASE, **over}, headers=headers)


@pytest.mark.parametrize(
    "over",
    [
        {"utc": "1849-12-31T23:59:59Z"},
        {"utc": "2150-01-01T00:00:00Z"},
        {"utc": "1975-03-12T05:30:00"},
        {"utc": "1975-03-12T06:30:00+01:00"},
        {"extra": 1},
        {"lat": 91},
    ],
)
def test_422(client, auth_headers, over):
    r = _post(client, auth_headers, **over)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"
    for v in over.values():
        assert str(v) not in r.text
    for secreto in ("1849", "2150-01-01", "40.4168", "1975-03-12"):
        assert secreto not in r.text
    assert '"input"' not in r.text


@pytest.mark.parametrize("utc", ["1850-01-01T00:00:00Z", "2149-12-31T23:59:00Z"])
def test_limites_validos(client, auth_headers, utc):
    assert _post(client, auth_headers, utc=utc).status_code == 200
