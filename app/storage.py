"""Historial de descargas.

Un JSON pequeño y legible a propósito: son decenas de registros, no millones, y
se puede abrir y arreglar con el bloc de notas. Una base de datos aquí sería
infraestructura para un problema que no existe.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from app import config

# Más allá de esto, el historial deja de aportar y solo crece.
MAX_ENTRIES = 50

_lock = threading.Lock()


def _file() -> Path:
    return config.DATA_DIR / "historial.json"


def _read() -> list[dict[str, Any]]:
    try:
        content = _file().read_text(encoding="utf-8")
    except OSError:
        return []

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        # Un JSON corrupto no debe tumbar la aplicación: se empieza de cero.
        return []
    return data if isinstance(data, list) else []


def add(filename: str, size: int, mode: str, platform: str) -> None:
    """Apunta una descarga terminada."""
    entry = {
        "filename": filename,
        "size": size,
        "mode": mode,
        "platform": platform,
        "date": datetime.now().isoformat(timespec="seconds"),
    }
    with _lock:
        items = _read()
        items.insert(0, entry)
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        _file().write_text(
            json.dumps(items[:MAX_ENTRIES], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def recent(limit: int = 15) -> list[dict[str, Any]]:
    """Las últimas descargas, de la más nueva a la más vieja."""
    with _lock:
        return _read()[:limit]


def clear() -> None:
    """Vacía el historial. Los archivos descargados no se tocan."""
    with _lock:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        _file().write_text("[]", encoding="utf-8")
