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


VENTANA = {
    "start_utc": "1975-03-12T05:00:00Z",
    "end_utc": "1975-03-12T06:00:00Z",
    "lat": 40.416775,
    "lon": -3.703790,
}


def test_logs_sin_pii_window(client, auth_headers, caplog, capfd):
    caplog.set_level(logging.DEBUG)
    capfd.readouterr()
    assert client.post("/v1/window", json=VENTANA, headers=auth_headers).status_code == 200
    assert (
        client.post("/v1/window", json={**VENTANA, "lat": 99}, headers=auth_headers).status_code
        == 422
    )
    assert client.post("/v1/window", json=VENTANA).status_code == 401
    cap = capfd.readouterr()
    texto = "\n".join([r.getMessage() for r in caplog.records] + [cap.out, cap.err])
    for p in PROHIBIDO:
        assert p not in texto, f"El log contiene {p!r}"


SECRETO = "lat=40.416775 lon=-3.703790 1975-03-12T05:30"


@pytest.mark.parametrize(
    ("ruta", "modulo"),
    [
        ("/v1/natal", "app.routes.natal"),
        ("/v1/wheel", "app.routes.wheel"),
        ("/v1/window", "app.routes.window"),
    ],
)
def test_excepcion_del_motor_sin_pii(
    client, auth_headers, caplog, capfd, monkeypatch, ruta, modulo
):
    """WR-01: un fallo del motor con PII en el mensaje no debe llegar a ningún log."""
    import importlib

    def _revienta(*_a, **_k):
        raise ValueError(SECRETO)

    funcion = "compute_window" if ruta == "/v1/window" else "compute_chart"
    monkeypatch.setattr(importlib.import_module(modulo), funcion, _revienta)
    caplog.set_level(logging.DEBUG)
    capfd.readouterr()
    payload = VENTANA if ruta == "/v1/window" else CASOS[1]
    r = client.post(ruta, json=payload, headers=auth_headers)
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    cap = capfd.readouterr()
    texto = "\n".join(
        [r.getMessage() + (r.exc_text or "") for r in caplog.records] + [cap.out, cap.err]
    )
    assert "ValueError" in texto
    for p in ["40.4167", "-3.7037", "1975-03-12", "05:30"]:
        assert p not in texto, f"El log contiene {p!r}"


def test_filtro_uvicorn_error_quita_traza():
    """WR-01: la traza que uvicorn adjunta en `uvicorn.error` se elimina."""
    from app.logging_setup import SinTrazaFilter, configure_logging

    configure_logging()
    assert any(isinstance(f, SinTrazaFilter) for f in logging.getLogger("uvicorn.error").filters)
    try:
        raise ValueError(SECRETO)
    except ValueError:
        import sys

        rec = logging.LogRecord(
            "uvicorn.error",
            logging.ERROR,
            __file__,
            1,
            "Exception in ASGI application",
            None,
            sys.exc_info(),
        )
    assert SinTrazaFilter().filter(rec)
    salida = logging.Formatter("%(message)s").format(rec)
    assert "ValueError" in salida
    assert SECRETO not in salida
    assert "Traceback" not in salida
