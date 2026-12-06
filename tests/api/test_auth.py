import pytest

PAYLOAD = {"utc": "1975-03-12T05:30:00Z", "lat": 40.4168, "lon": -3.7038}


def test_sin_cabecera(client):
    r = client.post("/v1/natal", json=PAYLOAD)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_clave_erronea(client):
    assert client.post("/v1/natal", json=PAYLOAD, headers={"X-Calc-Key": "mala"}).status_code == 401


def test_clave_con_espacios(client, api_key):
    h = {"X-Calc-Key": f" {api_key} "}
    assert client.post("/v1/natal", json=PAYLOAD, headers=h).status_code == 401


def test_prod_sin_clave_aborta(make_app):
    from fastapi.testclient import TestClient

    app = make_app(CALC_ENV="prod", CALC_API_KEY=None)
    with pytest.raises(RuntimeError, match="CALC_API_KEY"), TestClient(app):
        pass


def test_prod_clave_corta_aborta(make_app):
    from fastapi.testclient import TestClient

    app = make_app(CALC_ENV="prod", CALC_API_KEY="corta0123")
    with pytest.raises(RuntimeError, match="CALC_API_KEY"), TestClient(app):
        pass


def test_prod_sin_docs(make_app, api_key):
    from fastapi.testclient import TestClient

    app = make_app(CALC_ENV="prod", CALC_API_KEY="x" * 40)
    with TestClient(app) as c:
        assert c.get("/docs").status_code == 404
        assert c.get("/openapi.json").status_code == 404


def test_dev_sin_clave_siempre_401(make_app, api_key):
    from fastapi.testclient import TestClient

    app = make_app(CALC_ENV="dev", CALC_API_KEY=None)
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        r = c.post("/v1/natal", json=PAYLOAD, headers={"X-Calc-Key": api_key})
        assert r.status_code == 401
