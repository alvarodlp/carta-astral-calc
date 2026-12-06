import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def test_openapi_coincide_con_publicado(make_app):
    app = make_app(CALC_ENV="test")
    actual = json.loads(json.dumps(app.openapi()))
    publicado = json.loads((ROOT / "docs" / "openapi.json").read_text())
    assert actual == publicado, (
        "Regenera con 'uv run python tools/export_openapi.py' y revisa el cambio de contrato"
    )
    for p in ("/v1/natal", "/v1/window", "/v1/version", "/health"):
        assert p in actual["paths"]
    assert "ChartV1Body" in actual["components"]["schemas"]
    assert "WindowV1Body" in actual["components"]["schemas"]
