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


def clean_svg(svg: str) -> str:
    """Elimina <title>, <desc> y aria-labelledby (filtran fecha, hora y lugar)."""
    svg = _TITLE_RE.sub("", svg)
    svg = _DESC_RE.sub("", svg)
    svg = _ARIA_RE.sub("", svg)
    if "var(" in svg or "--kerykeion" in svg:
        raise RuntimeError("SVG con variables CSS: WeasyPrint lo dibujaría en blanco")
    return svg


def _drawer(computed: ComputedChart, theme: str, transparent_background: bool):
    return ChartDrawer(
        computed.chart_data,
        theme=theme,
        chart_language=CHART_LANGUAGE,
        style=CHART_STYLE,
        custom_title=CHART_TITLE,
        transparent_background=transparent_background,
    )


def render_wheel(
    computed: ComputedChart, theme: str = "classic", transparent_background: bool = False
) -> str:
    d = _drawer(computed, theme, transparent_background)
    return clean_svg(d.generate_wheel_only_svg_string(remove_css_variables=True))


def render_aspect_grid(
    computed: ComputedChart, theme: str = "classic", transparent_background: bool = False
) -> str:
    d = _drawer(computed, theme, transparent_background)
    return clean_svg(d.generate_aspect_grid_only_svg_string(remove_css_variables=True))
