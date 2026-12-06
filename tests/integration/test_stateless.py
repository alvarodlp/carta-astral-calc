import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent

CODIGO = """
import socket
def _bloq(*a, **k):
    raise OSError("red bloqueada")
socket.socket.connect = _bloq
socket.create_connection = _bloq
from datetime import datetime, UTC
import app.engine
from app.chart import compute_chart
for lat in (40.4, 66.7, -70.0):
    c = compute_chart(datetime(1990, 6, 15, 12, 0, tzinfo=UTC), lat, 10.0)
    assert c.body is not None
print("OK")
"""


@pytest.mark.skipif(os.geteuid() == 0, reason="los permisos no aplican como root")
def test_sin_disco_ni_red(tmp_path):
    home = tmp_path / "home"
    cwd = tmp_path / "cwd"
    home.mkdir()
    cwd.mkdir()
    eph = tmp_path / "eph"
    shutil.copytree(ROOT / "data" / "eph", eph)
    for f in eph.iterdir():
        f.chmod(0o444)
    eph.chmod(0o555)
    home.chmod(0o555)
    cwd.chmod(0o555)
    env = {
        **os.environ,
        "HOME": str(home),
        "CALC_EPH_DIR": str(eph),
        "CALC_ENV": "test",
        "PYTHONPATH": str(ROOT),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    try:
        r = subprocess.run(
            [sys.executable, "-c", CODIGO], cwd=cwd, env=env, capture_output=True, text=True,
            timeout=120, check=False,
        )
        assert r.returncode == 0, r.stderr[-800:]
        assert "OK" in r.stdout
        assert list(home.iterdir()) == [] and list(cwd.iterdir()) == []
        assert not (home / ".libephemeris").exists()
    finally:
        for d in (home, cwd, eph):
            d.chmod(0o755)
