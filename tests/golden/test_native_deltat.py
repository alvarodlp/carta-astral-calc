"""Test informativo: diferencia con el ΔT nativo de Swiss Ephemeris."""

import pytest

from tests.golden.conftest import CASE_IDS, ORACLE, angdiff_arcsec, chart_body

pytestmark = pytest.mark.golden


@pytest.mark.parametrize("cid", CASE_IDS)
def test_native_deltat_sun_moon(cid):
    """Con el ΔT automático de Swiss, Luna ≤ 20″ y Sol ≤ 3″.

    La diferencia procede del ΔT extrapolado (modelo por defecto de libephemeris frente al de
    Swiss). Un fallo aquí indica un cambio de política de ΔT en una nueva versión del motor
    que hay que revisar a propósito.
    """
    body, nat = chart_body(cid), ORACLE[cid]["native"]
    lon = {b["id"]: b["lon"] for b in body["bodies"]}
    assert angdiff_arcsec(lon["moon"], nat["moon"]) <= 20.0, cid
    assert angdiff_arcsec(lon["sun"], nat["sun"]) <= 3.0, cid
