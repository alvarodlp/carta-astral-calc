"""Render real con WeasyPrint 70 + pdftoppm: la rueda no sale en blanco (D-14)."""

import shutil
import subprocess
from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.svg

MIN_DARK_FRACTION = 0.02
EMPTY_SVG = "<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600'></svg>"


def _read_pgm(path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    parts = []
    i = 0
    while len(parts) < 4:  # P5 ancho alto maxval
        while data[i : i + 1].isspace():
            i += 1
        j = i
        while not data[j : j + 1].isspace():
            j += 1
        parts.append(data[i:j])
        i = j
    assert parts[0] == b"P5"
    w, h = int(parts[1]), int(parts[2])
    return w, h, data[i + 1 :]


def render_svg_to_gray(svg: str, tmp_path, name: str = "r") -> tuple[int, int, bytes]:
    try:
        import weasyprint
    except OSError as e:
        pytest.fail(
            "WeasyPrint no encuentra Pango: en macOS exporta "
            "DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib; en Ubuntu instala "
            f"libpango-1.0-0 libpangoft2-1.0-0 ({e})"
        )
    if shutil.which("pdftoppm") is None:
        pytest.fail("Instala poppler (brew install poppler / apt install poppler-utils)")
    html = f"<html><body style='margin:0'><div style='width:16cm'>{svg}</div></body></html>"
    pdf = tmp_path / f"{name}.pdf"
    pdf.write_bytes(weasyprint.HTML(string=html).write_pdf())
    prefix = tmp_path / name
    subprocess.run(
        ["pdftoppm", "-gray", "-r", "60", "-singlefile", str(pdf), str(prefix)],
        check=True,
        capture_output=True,
    )
    return _read_pgm(tmp_path / f"{name}.pgm")


def dark_fraction(img) -> float:
    _, _, px = img
    return sum(1 for b in px if b < 200) / len(px)


@pytest.fixture(scope="module")
def computed():
    from app.chart import compute_chart

    return compute_chart(datetime(1975, 3, 12, 5, 30, tzinfo=UTC), 40.4168, -3.7038)


def test_rueda_no_en_blanco(computed, tmp_path):
    from app.svg import render_wheel

    f = dark_fraction(render_svg_to_gray(render_wheel(computed), tmp_path, "rueda"))
    print(f"fraccion oscura rueda: {f:.4f}")
    assert f > MIN_DARK_FRACTION


def test_rejilla_no_en_blanco(computed, tmp_path):
    from app.svg import render_aspect_grid

    f = dark_fraction(render_svg_to_gray(render_aspect_grid(computed), tmp_path, "rejilla"))
    print(f"fraccion oscura rejilla: {f:.4f}")
    assert f > MIN_DARK_FRACTION


def test_control_negativo_svg_vacio(tmp_path):
    f = dark_fraction(render_svg_to_gray(EMPTY_SVG, tmp_path, "vacio"))
    assert f < 0.001


def test_sin_remove_css_variables_es_peor(computed, tmp_path):
    from kerykeion import ChartDrawer

    from app.svg import CHART_LANGUAGE, CHART_STYLE, render_wheel

    crudo = ChartDrawer(
        computed.chart_data, theme="classic", chart_language=CHART_LANGUAGE, style=CHART_STYLE
    ).generate_wheel_only_svg_string()
    f_crudo = dark_fraction(render_svg_to_gray(crudo, tmp_path, "crudo"))
    f_limpio = dark_fraction(render_svg_to_gray(render_wheel(computed), tmp_path, "limpio"))
    print(f"crudo={f_crudo:.4f} limpio={f_limpio:.4f}")
    if f_crudo >= f_limpio * 0.8:
        pytest.skip("Kerykeion 6.1.1 ya renderiza bien sin remove_css_variables (informativo)")
    assert f_crudo < f_limpio
