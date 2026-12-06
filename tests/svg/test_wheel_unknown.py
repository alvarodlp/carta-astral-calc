"""Rueda y rejilla sin casas (time_precision=unknown): render, cadenas prohibidas y ángulos."""

import os
import re
import shutil
import xml.etree.ElementTree as ET

import pytest

from tests.svg.test_forbidden_strings import FORBIDDEN
from tests.svg.test_wheel_renders import MIN_DARK_FRACTION, dark_fraction, render_svg_to_gray

pytestmark = pytest.mark.svg

ENDPOINTS = ["/v1/wheel", "/v1/aspect-grid"]
ANGLES_RE = re.compile(
    r"kr:house|kr:angularity|Ascendant|Medium_Coeli|Imum_Coeli|Descendant|Pars_Fortunae"
)
HOUSE_NODES = ("HouseSector", "HouseNumber", "Cusp")


def _payload(precision):
    return {
        "utc": "1975-03-12T05:30:00Z",
        "lat": 40.4168,
        "lon": -3.7038,
        "theme": "classic",
        "time_precision": precision,
    }


def _svg(client, auth_headers, endpoint, precision):
    r = client.post(endpoint, json=_payload(precision), headers=auth_headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/svg+xml")
    return r.text


@pytest.mark.parametrize("endpoint", ENDPOINTS)
def test_unknown_xml_valido_y_sin_cadenas_prohibidas(client, auth_headers, endpoint):
    svg = _svg(client, auth_headers, endpoint, "unknown")
    ET.fromstring(svg)
    low = svg.lower()
    for bad in FORBIDDEN:
        assert bad not in low, bad
    assert not ANGLES_RE.search(svg)


def test_rueda_unknown_no_en_blanco(client, auth_headers, tmp_path):
    svg = _svg(client, auth_headers, "/v1/wheel", "unknown")
    img = render_svg_to_gray(svg, tmp_path, "unknown")
    assert dark_fraction(img) > MIN_DARK_FRACTION
    if shutil.which("pdftoppm") and os.environ.get("CALC_KEEP_PNG"):
        import subprocess

        subprocess.run(
            ["pdftoppm", "-png", "-r", "80", "-singlefile", str(tmp_path / "unknown.pdf"),
             os.environ["CALC_KEEP_PNG"]],
            check=True,
        )


def test_rueda_unknown_sin_casas(client, auth_headers):
    exact = _svg(client, auth_headers, "/v1/wheel", "exact")
    unknown = _svg(client, auth_headers, "/v1/wheel", "unknown")
    for node in HOUSE_NODES:  # control positivo en exact
        assert f"kr:node='{node}'" in exact
        assert f"kr:node='{node}'" not in unknown
    # Los signos y planetas siguen presentes.
    assert unknown.count("kr:node='ZodiacSign'") == 12
    assert "kr:node='ChartPoint'" in unknown


def test_rotulos_de_angulos_solo_en_exact(client, auth_headers):
    exact = _svg(client, auth_headers, "/v1/wheel", "exact")
    unknown = _svg(client, auth_headers, "/v1/wheel", "unknown")
    assert ANGLES_RE.search(exact), "control positivo: exact debe contener ángulos"
    assert not ANGLES_RE.search(unknown)
    texts = set(re.findall(r">(Asc|MC|DC|IC|AC)<", exact))
    for t in texts:
        assert f">{t}<" not in unknown
    assert len(unknown) < len(exact)


def test_rejilla_unknown_ok(client, auth_headers):
    svg = _svg(client, auth_headers, "/v1/aspect-grid", "unknown")
    assert "<svg" in svg[:2000]
