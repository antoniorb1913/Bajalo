"""Registro de lo que pasa en el servidor.

Hasta ahora todo salía con `print()` y, cuando el servidor arranca con `pythonw`
(sin consola), esos mensajes se perdían en un archivo que se reescribía cada vez.
Un problema a las 23:00 en casa de otra persona no se puede investigar así.

Aquí hay una sola configuración: fecha en cada línea, nivel, y un archivo que
rota al llegar a un tamaño (para que nunca crezca sin control). Escribe en
`data/servidor.log`; el detalle está en `README.md`.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from app import config

NOMBRE = "bajalo"
ARCHIVO = "servidor.log"
TAMANO_MAXIMO = 1_000_000  # 1 MB por archivo
COPIAS = 3

_configurado = False


def configurar() -> logging.Logger:
    """Deja el registro listo. Se puede llamar varias veces sin duplicar líneas."""
    global _configurado

    logger = logging.getLogger(NOMBRE)
    if _configurado:
        return logger

    formato = logging.Formatter(
        "%(asctime)s  %(levelname)-7s  %(name)-13s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    archivo = RotatingFileHandler(
        config.DATA_DIR / ARCHIVO,
        maxBytes=TAMANO_MAXIMO,
        backupCount=COPIAS,
        encoding="utf-8",
    )
    archivo.setFormatter(formato)

    manejadores: list[logging.Handler] = [archivo]

    # Si hay consola (iniciar.bat), que también se vea ahí.
    if sys.stderr is not None:
        consola = logging.StreamHandler()
        consola.setFormatter(formato)
        manejadores.append(consola)

    # Se configura la raíz, no un logger suelto: así las peticiones de uvicorn y
    # los mensajes de la aplicación acaban en el mismo archivo y con el mismo
    # formato, en vez de ir cada uno por su lado.
    logging.basicConfig(level=logging.INFO, handlers=manejadores, force=True)

    _configurado = True
    return logger


def log() -> logging.Logger:
    """Acceso corto al registro: `log().info("...")`."""
    return configurar()
