"""Guarda: si Kerykeion cambia sus hooks privados, la rueda sin casas dejaría de funcionar."""

import importlib.metadata

from kerykeion import ChartDrawer


def test_hooks_privados_existen():
    for name in ("_setup_single_wheel_houses", "_setup_house_sectors"):
        assert callable(getattr(ChartDrawer, name, None)), name


def test_kerykeion_fijado():
    assert importlib.metadata.version("kerykeion") == "6.1.1"
