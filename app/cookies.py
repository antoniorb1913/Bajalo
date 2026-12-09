"""Gestión del archivo de cookies (cookies.txt).

Instagram (y a veces YouTube) exigen sesión iniciada para servir contenido. En vez
de pedir usuario y contraseña, se acepta el `cookies.txt` que exporta el
navegador: es equivalente a estar dentro del navegador, sin guardar credenciales.

El archivo son credenciales de sesión: vive en `data/` (ignorado por git), no se
sirve nunca por HTTP y solo lo lee el motor de descarga.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from app import config
from app.errors import BajaloError

# Un cookies.txt real ocupa unos pocos KB. 5 MB ya es un abuso.
MAX_BYTES = 5 * 1024 * 1024


def status() -> dict[str, Any]:
    """¿Hay cookies cargadas? ¿De cuándo y cuánto ocupan?"""
    path = config.COOKIES_FILE
    if not path.exists():
        return {"existe": False, "tamano": 0, "fecha": None}

    info = path.stat()
    return {
        "existe": True,
        "tamano": info.st_size,
        "fecha": datetime.fromtimestamp(info.st_mtime).isoformat(timespec="seconds"),
    }


def save(content: bytes) -> int:
    """Guarda el cookies.txt después de comprobar que lo parece."""
    if not content:
        raise BajaloError("El archivo está vacío.")
    if len(content) > MAX_BYTES:
        raise BajaloError("Ese archivo es demasiado grande para ser un cookies.txt.")

    texto = content.decode("utf-8", errors="replace")
    if "Netscape HTTP Cookie File" not in texto and "\t" not in texto:
        raise BajaloError(
            "Ese archivo no parece un cookies.txt. Exporta las cookies en formato Netscape."
        )

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.COOKIES_FILE.write_bytes(content)

    # Solo el dueño debe poder leerlo: son credenciales de sesión.
    try:
        os.chmod(config.COOKIES_FILE, 0o600)
    except OSError as exc:
        print(f"  Aviso: no se han podido ajustar los permisos de cookies.txt: {exc}")

    return len(content)


def delete() -> None:
    """Borra las cookies guardadas."""
    config.COOKIES_FILE.unlink(missing_ok=True)
