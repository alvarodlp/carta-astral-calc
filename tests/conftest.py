import os
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_EPH = _ROOT / "data" / "eph"
os.environ["CALC_EPH_DIR"] = str(_EPH)
os.environ["CALC_ENV"] = "test"
os.environ["CALC_API_KEY"] = "test-key-0123456789-0123456789-0123456789"

for _f in ("base_core.leb2", "base_asteroids.leb2"):
    if not (_EPH / _f).exists():
        pytest.exit("Faltan datos LEB2: ejecuta 'uv run python tools/fetch_data.py'", returncode=2)


@pytest.fixture
def api_key() -> str:
    return os.environ["CALC_API_KEY"]


@pytest.fixture
def make_app(monkeypatch):
    """Construye una app nueva con variables de entorno concretas."""
    from app.main import create_app
    from app.settings import get_settings

    def _make(**env):
        for k, v in env.items():
            if v is None:
                monkeypatch.delenv(k, raising=False)
            else:
                monkeypatch.setenv(k, v)
        get_settings.cache_clear()
        return create_app()

    yield _make
    get_settings.cache_clear()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(), raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def auth_headers(api_key) -> dict:
    return {"X-Calc-Key": api_key}
