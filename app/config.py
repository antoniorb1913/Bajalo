"""Configuración central del proyecto.

Todo lo que puede cambiar entre máquinas (rutas, puerto, nombre) vive aquí, para que
el resto del código no tenga rutas ni números escritos a mano.
"""

from __future__ import annotations

import os
from pathlib import Path

# --- Rutas -------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"
COOKIES_FILE = DATA_DIR / "cookies.txt"
TOKEN_FILE = DATA_DIR / "token.txt"
ENLACE_FILE = DATA_DIR / "enlace.txt"

# Identificador de la carpeta "Descargas" en el registro de Windows.
_DOWNLOADS_GUID = "{374DE290-123F-4565-9164-39C4925E467B}"


def _windows_downloads_folder() -> Path | None:
    """Carpeta de Descargas según Windows.

    No se puede suponer `~/Downloads`: esa carpeta puede existir en C: y aun así
    estar redirigida a otra unidad, que es justo lo que pasa en muchos equipos.
    Windows guarda la ubicación real en el registro.
    """
    try:
        import winreg  # solo existe en Windows
    except ImportError:
        return None

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, _DOWNLOADS_GUID)
    except OSError:
        return None

    folder = Path(os.path.expandvars(value))
    return folder if folder.is_dir() else None


def _default_downloads_dir() -> Path:
    """Carpeta donde se guardan las descargas.

    Es la de Windows porque es donde la gente las busca. Enterrarlas dentro del
    proyecto equivale a que no las encuentre nadie.
    """
    known = _windows_downloads_folder()
    if known is not None:
        return known

    fallback = Path.home() / "Downloads"
    return fallback if fallback.is_dir() else BASE_DIR / "downloads"


# Se puede forzar otra carpeta con BAJALO_DOWNLOADS (lo usan las pruebas).
_env_downloads = os.getenv("BAJALO_DOWNLOADS")
DOWNLOADS_DIR = (
    Path(_env_downloads).expanduser() if _env_downloads else _default_downloads_dir()
)

# --- Identidad ---------------------------------------------------------------

APP_NAME = "Bájalo"
APP_VERSION = "0.1.0"

# --- Servidor ----------------------------------------------------------------

HOST = os.getenv("BAJALO_HOST", "127.0.0.1")
PORT = int(os.getenv("BAJALO_PORT", "8000"))
APP_URL = f"http://{HOST}:{PORT}"

# En pruebas y en desarrollo no queremos que se abra el navegador solo.
OPEN_BROWSER = os.getenv("BAJALO_NO_BROWSER") != "1"
