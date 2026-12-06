PAYLOAD = {"utc": "1975-03-12T05:30:00Z", "lat": 40.4168, "lon": -3.7038}


def test_natal_por_defecto_exact(client, auth_headers):
    r = client.post("/v1/natal", json=PAYLOAD, headers=auth_headers)
    assert r.status_code == 200
    d = r.json()
    assert d["time_precision"] == "exact"
    assert len(d["houses"]) == 12
    assert d["calc_profile"]["version"] == "calc-profile.2"


def test_natal_unknown(client, auth_headers):
    r = client.post("/v1/natal", json={**PAYLOAD, "time_precision": "unknown"}, headers=auth_headers)
    assert r.status_code == 200
    d = r.json()
    assert d["time_precision"] == "unknown"
    assert d["angles"] is None and d["houses"] == []
    assert all(b["house"] is None for b in d["bodies"])
    assert {"no_angles", "no_houses", "no_part_of_fortune"} <= set(d["limitations"])
    assert all(b["id"] != "part_of_fortune" for b in d["bodies"])
    for a in d["aspects"]:
        assert not ({a["a"], a["b"]} & {"asc", "mc", "part_of_fortune"})


def test_time_precision_invalido_422_sin_eco(client, auth_headers):
    r = client.post("/v1/natal", json={**PAYLOAD, "time_precision": "otro"}, headers=auth_headers)
    assert r.status_code == 422
    assert "40.4168" not in r.text


def test_sin_clave_401(client):
    r = client.post("/v1/natal", json={**PAYLOAD, "time_precision": "unknown"})
    assert r.status_code == 401
