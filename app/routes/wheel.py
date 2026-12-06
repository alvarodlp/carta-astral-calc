from collections.abc import Callable

from fastapi import APIRouter, Depends, Response

from app.chart import compute_chart
from app.errors import calculo_sin_pii
from app.schemas import WheelRequest
from app.security import require_calc_key
from app.svg import render_aspect_grid, render_wheel

router = APIRouter(prefix="/v1")

_SVG_RESPONSES = {200: {"content": {"image/svg+xml": {}}, "description": "SVG en español"}}


def _svg_response(req: WheelRequest, render: Callable[..., str]) -> Response:
    with calculo_sin_pii():
        computed = compute_chart(req.utc, req.lat, req.lon, req.time_precision)
        svg = render(computed, req.theme, req.transparent_background)
    return Response(
        content=svg,
        media_type="image/svg+xml; charset=utf-8",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.post(
    "/wheel",
    response_class=Response,
    responses=_SVG_RESPONSES,
    dependencies=[Depends(require_calc_key)],
    summary="Rueda natal SVG (solo la rueda, en español, sin datos personales)",
)
def wheel(req: WheelRequest) -> Response:
    return _svg_response(req, render_wheel)


@router.post(
    "/aspect-grid",
    response_class=Response,
    responses=_SVG_RESPONSES,
    dependencies=[Depends(require_calc_key)],
    summary="Rejilla de aspectos SVG (en español, sin datos personales)",
)
def aspect_grid(req: WheelRequest) -> Response:
    return _svg_response(req, render_aspect_grid)
