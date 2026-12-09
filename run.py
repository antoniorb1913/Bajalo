"""Arranque pensado para doble clic.

Hace tres cosas que lanzar `uvicorn` a pelo no hace, y que marcan la diferencia
para quien no es técnico:

1. Si Bájalo ya estaba abierto, no da error: abre el navegador y se cierra.
2. Espera a que el servidor responda de verdad antes de abrir el navegador.
3. Abre el navegador con el mecanismo nativo del sistema, no con heurísticas
   de la biblioteca estándar que fallan en silencio.
"""

from __future__ import annotations

import os
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn

from app import config

# A 0,1 s por intento, esto da unos 15 segundos de margen para que arranque.
WAIT_ATTEMPTS = 150
WAIT_INTERVAL = 0.1


def is_running() -> bool:
    """¿Hay un Bájalo escuchando ya en este puerto?

    Se pregunta por `/api/salud` en vez de solo comprobar el puerto: si el
    puerto está ocupado por otro programa, no queremos abrir su web.
    """
    try:
        with urllib.request.urlopen(
            f"{config.APP_URL}/api/salud", timeout=0.8
        ) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError):
        return False


def open_browser() -> None:
    """Abre el navegador por el mecanismo nativo del sistema.

    `os.startfile` es lo mismo que hace el Explorador al abrir un enlace, y es
    lo que funciona de verdad en Windows. `webbrowser` queda como respaldo.
    """
    if sys.platform == "win32":
        try:
            os.startfile(config.APP_URL)  # type: ignore[attr-defined]
            return
        except OSError:
            pass
    webbrowser.open(config.APP_URL)


def open_when_ready() -> None:
    """Espera a que el servidor responda y entonces abre el navegador."""
    for _ in range(WAIT_ATTEMPTS):
        if is_running():
            open_browser()
            return
        time.sleep(WAIT_INTERVAL)


def main() -> None:
    if is_running():
        print(f"Bájalo ya estaba funcionando en {config.APP_URL}")
        if config.OPEN_BROWSER:
            open_browser()
        return

    if config.OPEN_BROWSER:
        print(f"Abriendo el navegador en {config.APP_URL}")
        print("Si no se abre solo, copia esa dirección en el navegador.\n")
        threading.Thread(target=open_when_ready, daemon=True).start()

    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT, log_level="info")


if __name__ == "__main__":
    main()
