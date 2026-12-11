"""Historial de descargas.

Un JSON pequeño y legible a propósito: son decenas de registros, no millones, y
se puede abrir y arreglar con el bloc de notas. Una base de datos aquí sería
infraestructura para un problema que no existe.

Cada entrada se apunta con el identificador del navegador que la pidió, para que
cada persona vea solo su historial. Las entradas antiguas (sin identificador) las
sigue viendo todo el mundo: son de antes de que existiera la separación.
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


def _write(items: list[dict[str, Any]]) -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    _file().write_text(
        json.dumps(items[:MAX_ENTRIES], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def add(filename: str, size: int, mode: str, platform: str, device: str = "") -> None:
    """Apunta una descarga terminada."""
    entry = {
        "filename": filename,
        "size": size,
        "mode": mode,
        "platform": platform,
        "device": device,
        "date": datetime.now().isoformat(timespec="seconds"),
    }
    with _lock:
        items = _read()
        items.insert(0, entry)
        _write(items)


def recent(limit: int = 15, device: str | None = None) -> list[dict[str, Any]]:
    """Las últimas descargas, de la más nueva a la más vieja.

    Con `device` se filtran las de ese navegador más las antiguas (sin dueño).
    Sin `device` se devuelven todas.
    """
    with _lock:
        items = _read()

    if device is None:
        return items[:limit]

    propias = [i for i in items if not i.get("device") or i.get("device") == device]
    return propias[:limit]


def clear(device: str | None = None) -> None:
    """Vacía el historial. Los archivos descargados no se tocan.

    Con `device` se borran solo las entradas de ese navegador y las antiguas,
    que es exactamente lo que esa persona está viendo.
    """
    with _lock:
        items = _read()
        if device is None:
            _write([])
            return
        _write([i for i in items if i.get("device") and i.get("device") != device])
