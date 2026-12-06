"""Rueda natal y rejilla de aspectos como SVG en español, limpios de datos personales."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from kerykeion import ChartDrawer

import app.engine  # noqa: F401  (ANTES que kerykeion)

if TYPE_CHECKING:
    from app.chart import ComputedChart

CHART_LANGUAGE = "ES"
CHART_STYLE = "classic"
CHART_TITLE = "Carta natal"

_TITLE_RE = re.compile(r"<title\b[^>]*>.*?</title\s*>", re.DOTALL | re.IGNORECASE)
_DESC_RE = re.compile(r"<desc\b[^>]*>.*?</desc\s*>", re.DOTALL | re.IGNORECASE)
_ARIA_RE = re.compile(r"""\s+aria-labelledby\s*=\s*(?:'[^']*'|"[^"]*")""", re.IGNORECASE)
_KR_HOUSE_RE = re.compile(r"""\s+kr:house\s*=\s*(?:'[^']*'|"[^"]*")""")
_KR_ANGULARITY_RE = re.compile(r"""\s+kr:angularity\s*=\s*(?:'[^']*'|"[^"]*")""")
_ANGLE_SYMBOL_RE = re.compile(
    r"""<symbol\b[^>]*\bid\s*=\s*['"](?:Ascendant|Medium_Coeli|Imum_Coeli|Descendant|Pars_[A-Za-z_]+)['"][^>]*>.*?</symbol\s*>""",
    re.DOTALL,
)


class _HouselessDrawer(ChartDrawer):
    """ChartDrawer sin casas. Kerykeion 6.1.1 fijado (==); test de guarda en tests/unit/test_drawer_hooks.py."""

    def _setup_single_wheel_houses(self, template_dict, houses_list):
        template_dict["makeHouses"] = ""

    def _setup_house_sectors(self, template_dict, houses_list, second_houses_list=None):
        template_dict["makeHouseSectors"] = ""


def strip_houseless_svg(svg: str) -> str:
    """Quita atributos kr:house/kr:angularity y símbolos de ángulos (modo unknown)."""
    svg = _KR_HOUSE_RE.sub("", svg)
    svg = _KR_ANGULARITY_RE.sub("", svg)
    return _ANGLE_SYMBOL_RE.sub("", svg)


def clean_svg(svg: str) -> str:
    """Elimina <title>, <desc> y aria-labelledby (filtran fecha, hora y lugar)."""
    svg = _TITLE_RE.sub("", svg)
    svg = _DESC_RE.sub("", svg)
    svg = _ARIA_RE.sub("", svg)
    if "var(" in svg or "--kerykeion" in svg:
        raise RuntimeError("SVG con variables CSS: WeasyPrint lo dibujaría en blanco")
    return svg


def _drawer(computed: ComputedChart, theme: str, transparent_background: bool):
    cls = _HouselessDrawer if computed.time_precision == "unknown" else ChartDrawer
    return cls(
        computed.chart_data,
        theme=theme,
        chart_language=CHART_LANGUAGE,
        style=CHART_STYLE,
        custom_title=CHART_TITLE,
        transparent_background=transparent_background,
    )


def _finish(computed: ComputedChart, svg: str) -> str:
    svg = clean_svg(svg)
    return strip_houseless_svg(svg) if computed.time_precision == "unknown" else svg


def render_wheel(
    computed: ComputedChart, theme: str = "classic", transparent_background: bool = False
) -> str:
    d = _drawer(computed, theme, transparent_background)
    return _finish(computed, d.generate_wheel_only_svg_string(remove_css_variables=True))


def render_aspect_grid(
    computed: ComputedChart, theme: str = "classic", transparent_background: bool = False
) -> str:
    d = _drawer(computed, theme, transparent_background)
    return _finish(computed, d.generate_aspect_grid_only_svg_string(remove_css_variables=True))
