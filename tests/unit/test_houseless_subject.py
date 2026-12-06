from datetime import UTC, datetime

from app.chart import _houseless_subject, compute_chart
from app.svg import strip_houseless_svg

UTC_DT = datetime(1975, 3, 12, 10, 30, tzinfo=UTC)


def test_sujeto_de_dibujo_y_original_intacto():
    c = compute_chart(UTC_DT, 40.4, -3.7, "unknown")
    orig_fh = c.subject.first_house.abs_pos
    d = _houseless_subject(c.subject)
    assert d.first_house.abs_pos == 0.0
    assert d.seventh_house.abs_pos == 180.0
    assert c.subject.first_house.abs_pos == orig_fh


def test_body_unknown_sin_angulos_ni_casas():
    b = compute_chart(UTC_DT, 40.4, -3.7, "unknown").body
    assert b["angles"] is None
    assert b["houses"] == []
    assert all(x["house"] is None for x in b["bodies"])


def test_strip_houseless_svg():
    svg = (
        "<svg><g kr:house='3' kr:angularity='angular'><path/></g>"
        "<symbol id='Ascendant'><path/></symbol><symbol id='Pars_Fortunae'>x</symbol>"
        "<symbol id='Sun'><path/></symbol></svg>"
    )
    out = strip_houseless_svg(svg)
    assert "kr:house" not in out and "kr:angularity" not in out
    assert "Ascendant" not in out and "Pars_" not in out
    assert "id='Sun'" in out
