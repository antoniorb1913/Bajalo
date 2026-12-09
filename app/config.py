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
DOWNLOADS_DIR = BASE_DIR / "downloads"
DATA_DIR = BASE_DIR / "data"
COOKIES_FILE = DATA_DIR / "cookies.txt"

# --- Identidad ---------------------------------------------------------------

APP_NAME = "Bájalo"
APP_VERSION = "0.1.0"

# --- Servidor ----------------------------------------------------------------

HOST = os.getenv("BAJALO_HOST", "127.0.0.1")
PORT = int(os.getenv("BAJALO_PORT", "8000"))
APP_URL = f"http://{HOST}:{PORT}"

# En pruebas y en desarrollo no queremos que se abra el navegador solo.
OPEN_BROWSER = os.getenv("BAJALO_NO_BROWSER") != "1"
