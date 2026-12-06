from fastapi import APIRouter, Depends

from app.chart import compute_chart
from app.errors import calculo_sin_pii
from app.schemas import ChartV1Body, NatalRequest
from app.security import require_calc_key

router = APIRouter(prefix="/v1")


@router.post(
    "/natal",
    response_model=ChartV1Body,
    dependencies=[Depends(require_calc_key)],
    summary="Carta natal chart.v1 desde instante UTC y coordenadas",
)
def natal(req: NatalRequest) -> ChartV1Body:
    # Síncrono: Kerykeion usa un RLock global; FastAPI lo ejecuta en el pool de hilos.
    with calculo_sin_pii():
        return compute_chart(req.utc, req.lat, req.lon, req.time_precision).body
