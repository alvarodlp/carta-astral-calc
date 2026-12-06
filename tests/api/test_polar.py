import pytest


@pytest.mark.parametrize("lat", [66.7, 78.2, -70])
def test_polar_fallback(client, auth_headers, lat):
    r = client.post("/v1/natal", json={"utc": "1990-06-15T12:00:00Z", "lat": lat, "lon": 25.0},
                    headers=auth_headers)
    assert r.status_code == 200
    assert "house_system_fallback_porphyry" in r.json()["limitations"]


def test_no_polar(client, auth_headers):
    r = client.post("/v1/natal", json={"utc": "1990-06-15T12:00:00Z", "lat": 66.4, "lon": 25.0},
                    headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["limitations"] == []
