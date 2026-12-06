from fastapi import APIRouter, Depends

from app.errors import calculo_sin_pii
from app.schemas import WindowRequest, WindowV1Body
from app.security import require_calc_key
from app.window import compute_window

router = APIRouter(prefix="/v1")


@router.post(
    "/window",
    response_model=WindowV1Body,
    dependencies=[Depends(require_calc_key)],
    summary="Barrido de una ventana UTC: signos, cambios y casas posibles (sin datos personales)",
)
def window(req: WindowRequest) -> WindowV1Body:
    with calculo_sin_pii():
        return compute_window(req.start_utc, req.end_utc, req.lat, req.lon)
