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
