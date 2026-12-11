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
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn

from app import config, logs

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


def _preparar_salida() -> None:
    """Con `pythonw` no hay consola: `sys.stdout` y `sys.stderr` son `None`.

    En ese caso cualquier `print`, o cualquier mensaje de uvicorn, revienta el
    proceso nada más arrancar. La salida se manda a la nada y el diagnóstico se
    queda en `data/servidor.log`, que lleva `app.logs` con fecha y rotación; así
    no hay dos procesos escribiendo en el mismo archivo (en Windows eso rompe la
    rotación).
    """
    if sys.stdout is not None and sys.stderr is not None:
        return

    vacio = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115 - vive lo que el proceso
    sys.stdout = sys.stdout or vacio
    sys.stderr = sys.stderr or vacio

    # Un error que nadie captura no puede desaparecer sin rastro.
    def _error_principal(tipo, valor, traza):
        logs.log().error("Error no controlado", exc_info=(tipo, valor, traza))

    def _error_en_hilo(datos):
        logs.log().error(
            "Error no controlado en un hilo de descarga",
            exc_info=(datos.exc_type, datos.exc_value, datos.exc_traceback),
        )

    sys.excepthook = _error_principal
    threading.excepthook = _error_en_hilo


def nueva_clave() -> None:
    """Genera una clave de acceso nueva y reescribe el enlace.

    Hace falta cuando el enlace se ha compartido de más: se cambia la clave, se
    guarda en `data/token.txt`, se escribe el enlace nuevo en `data/enlace.txt` y
    los dispositivos que tenían la anterior dejan de entrar hasta que abran el
    enlace nuevo.
    """
    token = secrets.token_urlsafe(32)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.TOKEN_FILE.write_text(token, encoding="utf-8")

    enlace = f"{config.APP_URL}/?t={token}"
    config.ENLACE_FILE.write_text(
        "Enlace de acceso a Bájalo (NO compartir sin querer):\n" + enlace + "\n",
        encoding="utf-8",
    )
    logs.log().info("Clave de acceso renovada")

    print("\n  Clave nueva generada.")
    print(f"  Guardada en:  {config.TOKEN_FILE}")
    print(f"  Enlace nuevo: {enlace}")
    print("\n  Los navegadores que ya estaban dentro tendrán que abrir el enlace")
    print("  nuevo. Quien no lo tenga, no entra.\n")


def main() -> None:
    # Va antes de nada: esto se ejecuta desde una consola y tiene que verse.
    if "--nueva-clave" in sys.argv:
        nueva_clave()
        return

    _preparar_salida()
    logs.configurar()

    # El autoarranque del sistema usa --no-browser: al encender el PC el
    # servidor debe quedar listo sin abrirle una pestaña a nadie.
    con_navegador = config.OPEN_BROWSER and "--no-browser" not in sys.argv

    if is_running():
        logs.log().info("Bájalo ya estaba funcionando en %s", config.APP_URL)
        if con_navegador:
            open_browser()
        return

    if con_navegador:
        logs.log().info("Abriendo el navegador en %s", config.APP_URL)
        threading.Thread(target=open_when_ready, daemon=True).start()

    # log_config=None: el registro lo lleva `app.logs`, para que las peticiones y
    # los mensajes de la aplicación acaben en el mismo archivo.
    uvicorn.run(
        "app.main:app",
        host=config.HOST,
        port=config.PORT,
        log_level="info",
        log_config=None,
    )


if __name__ == "__main__":
    main()
