from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent


def test_licencia_agpl():
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in (ROOT / "LICENSE").read_text()


def test_readme_menciona_agpl_y_source_url():
    readme = (ROOT / "README.md").read_text()
    assert "AGPL" in readme and "source_url" in readme


def test_source_url_configurable(make_app):
    app = make_app(CALC_SOURCE_URL="https://example.org/src")
    with TestClient(app) as c:
        assert c.get("/v1/version").json()["source_url"] == "https://example.org/src"


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "http://github.com/u/calc",
        "https://example.invalid/carta-astral-calc",
        "https://foo.invalid/x",
        "https://example.org/src",
        "https://",
    ],
)
def test_prod_source_url_no_valida_aborta(make_app, url):
    """WR-02: en prod el arranque exige una `source_url` https real (AGPL §13)."""
    app = make_app(CALC_ENV="prod", CALC_API_KEY="x" * 40, CALC_SOURCE_URL=url)
    with pytest.raises(RuntimeError, match="CALC_SOURCE_URL"), TestClient(app):
        pass


def test_prod_source_url_valida_arranca(make_app):
    app = make_app(
        CALC_ENV="prod", CALC_API_KEY="x" * 40, CALC_SOURCE_URL="https://github.com/u/calc"
    )
    with TestClient(app) as c:
        assert c.get("/v1/version").json()["source_url"] == "https://github.com/u/calc"
