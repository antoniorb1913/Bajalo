"""Actualización del motor de descarga (yt-dlp).

yt-dlp se queda viejo cada vez que YouTube cambia algo, y entonces la app deja de
descargar sin que el usuario haya hecho nada. Esto permite actualizarlo desde la
propia interfaz, sin abrir una consola.

Aviso importante: la versión nueva **no entra en vigor hasta reiniciar la app**.
Python ya tiene el módulo cargado en memoria y no se puede recargar a mitad de
ejecución, así que la interfaz lo dice claramente.
"""

from __future__ import annotations

import subprocess
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _version

from app import config
from app.errors import MotorError

PAQUETE = "yt-dlp"
TIMEOUT_SEGUNDOS = 180


def installed_version() -> str:
    """Versión que hay instalada en el disco (no la que está en memoria)."""
    try:
        return _version(PAQUETE)
    except PackageNotFoundError:
        return "desconocida"


def update() -> tuple[str, bool]:
    """Instala la última versión y devuelve (versión nueva, si hubo cambio)."""
    antes = installed_version()

    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--upgrade",
            "--quiet",
            "--disable-pip-version-check",
            PAQUETE,
        ],
        cwd=config.BASE_DIR,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SEGUNDOS,
        check=False,
    )

    if resultado.returncode != 0:
        # El detalle técnico va a la consola; al usuario se le da una frase útil.
        print(
            f"  Fallo actualizando {PAQUETE}: {(resultado.stderr or '').strip()[-400:]}"
        )
        raise MotorError(
            "No se ha podido actualizar el motor. Comprueba la conexión e inténtalo otra vez."
        )

    despues = installed_version()
    return despues, antes != despues
