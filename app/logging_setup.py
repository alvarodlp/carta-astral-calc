"""Configuración de logs sin datos personales."""

import logging


class SinTrazaFilter(logging.Filter):
    """Quita la traza y el mensaje de la excepción adjunta a un registro (WR-01).

    Uvicorn registra en `uvicorn.error` las excepciones que escapan de la app con el traceback
    completo, cuyo mensaje puede contener datos de nacimiento. Solo se conserva el tipo.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        if record.exc_info or record.exc_text:
            exc = record.exc_info[1] if record.exc_info else None
            tipo = type(exc).__name__ if exc is not None else "excepción"
            record.msg = f"{record.getMessage()} ({tipo}; traza omitida)"
            record.args = None
            record.exc_info = None
            record.exc_text = None
            record.stack_info = None
        return True


_FILTRO_SIN_TRAZA = SinTrazaFilter()


def configure_logging() -> None:
    """Silencia los loggers del motor y fija un formato sin cuerpos de petición.

    Kerykeion emite la latitud en el aviso de latitud polar (Pitfall 4), por lo que sus
    loggers y los de libephemeris se llevan a CRITICAL y se desactiva su propagación (D-15).
    """
    for nombre in ("kerykeion", "libephemeris"):
        logger = logging.getLogger(nombre)
        logger.setLevel(logging.CRITICAL)
        logger.propagate = False
    logging.getLogger("uvicorn.access").setLevel(logging.CRITICAL)
    for nombre in ("uvicorn.error", "uvicorn"):
        logger = logging.getLogger(nombre)
        if _FILTRO_SIN_TRAZA not in logger.filters:
            logger.addFilter(_FILTRO_SIN_TRAZA)
    logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
