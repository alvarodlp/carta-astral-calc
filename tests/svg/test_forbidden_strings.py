import re
import xml.etree.ElementTree as ET

import pytest

pytestmark = pytest.mark.svg

LATS = [40.123457, 70.0]
LON = -3.987653
FORBIDDEN = [
    "var(",
    "--kerykeion",
    "<title",
    "<desc",
    "aria-labelledby",
    "greenwich",
    "gmt",
    "utc",
    "carta natal",
    "40.1234",
    "3.9876",
    "1975",
]


def _payload(lat, theme):
    return {"utc": "1975-03-12T05:30:00Z", "lat": lat, "lon": LON, "theme": theme}


@pytest.mark.parametrize("endpoint", ["/v1/wheel", "/v1/aspect-grid"])
@pytest.mark.parametrize("theme", ["classic", "dark"])
@pytest.mark.parametrize("lat", LATS)
def test_svg_limpio(client, auth_headers, endpoint, theme, lat):
    r = client.post(endpoint, json=_payload(lat, theme), headers=auth_headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/svg+xml")
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-content-type-options"] == "nosniff"
    svg = r.text
    assert "<svg" in svg[:2000]  # tras el comentario de licencia de los glifos
    low = svg.lower()
    for bad in FORBIDDEN:
        assert bad not in low, bad
    assert not re.search(r"\b1975\b", svg)
    assert not re.search(r"\d{4}-\d{2}-\d{2}", svg)
    assert not re.search(r"\b\d{1,2}:\d{2}\b", svg)
    ET.fromstring(svg)


@pytest.mark.parametrize("endpoint", ["/v1/wheel", "/v1/aspect-grid"])
def test_sin_clave_401(client, endpoint):
    assert client.post(endpoint, json=_payload(40.0, "classic")).status_code == 401


@pytest.mark.parametrize("endpoint", ["/v1/wheel", "/v1/aspect-grid"])
def test_validacion_422(client, auth_headers, endpoint):
    base = {"utc": "1975-03-12T05:30:00Z", "lat": 40.0, "lon": -3.0}
    for bad in (
        {**base, "theme": "neon"},
        {**base, "extra": 1},
        {**base, "utc": "1700-01-01T00:00:00Z"},
    ):
        assert client.post(endpoint, json=bad, headers=auth_headers).status_code == 422


def test_clean_svg_rechaza_variables_css():
    from app.svg import clean_svg

    with pytest.raises(RuntimeError):
        clean_svg("<svg style='fill:var(--x)'/>")
    out = clean_svg("<svg aria-labelledby='a b'><title id='a'>x\ny</title><desc>d</desc></svg>")
    assert out == "<svg></svg>"
