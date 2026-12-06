import logging
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from app.engine import ACTIVE_POINTS, build_subject, selftest
from app.logging_setup import configure_logging
from app.settings import Settings

ROOT = Path(__file__).resolve().parents[2]
T0 = datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC)


def test_chiron_y_sol_desde_leb():
    s = build_subject(T0, 40.0, -3.7)
    assert s.chiron.source == "LEB"
    assert s.chiron.precision_class != "approximate"
    assert s.sun.source == "LEB"


def test_metadatos_neutros_sin_greenwich():
    s = build_subject(T0, 40.0, -3.7)
    assert s.city == "-"
    assert s.nation == "--"
    assert "Greenwich" not in f"{s.city}{s.nation}"


def test_segundos_respetados():
    a = build_subject(T0, 40.0, -3.7)
    b = build_subject(datetime(2000, 1, 1, 12, 0, 45, tzinfo=UTC), 40.0, -3.7)
    delta = (b.julian_day - a.julian_day) * 86400
    assert abs(delta - 45) < 1


def test_selftest_ok():
    selftest()


def test_selftest_sin_datos_falla_en_subproceso(tmp_path):
    env = {**os.environ, "CALC_EPH_DIR": str(tmp_path), "PYTHONPATH": str(ROOT)}
    r = subprocess.run(
        [sys.executable, "-c", "import app.engine as e; e.selftest()"],
        env=env, capture_output=True, text=True, cwd=ROOT, check=False,
    )  # fmt: skip
    assert r.returncode != 0
    assert "EngineSelfTestError" in r.stderr


def test_logging_silenciado():
    configure_logging()
    for nombre in ("kerykeion", "libephemeris"):
        assert logging.getLogger(nombre).getEffectiveLevel() >= logging.CRITICAL


def test_settings_por_defecto(monkeypatch):
    for k in ("CALC_ENV", "CALC_API_KEY", "CALC_SOURCE_URL", "CALC_EPH_DIR"):
        monkeypatch.delenv(k, raising=False)
    s = Settings()
    assert s.env == "prod"
    assert s.api_key is None
    assert s.source_url == ""
    assert s.eph_dir == ROOT / "data" / "eph"


def test_puntos_activos_sin_angulos_opuestos():
    assert "Descendant" not in ACTIVE_POINTS and "Imum_Coeli" not in ACTIVE_POINTS
