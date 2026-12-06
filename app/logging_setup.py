"""Configuración de logs sin datos personales."""

import logging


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
    logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
