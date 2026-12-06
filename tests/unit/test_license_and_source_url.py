from pathlib import Path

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
