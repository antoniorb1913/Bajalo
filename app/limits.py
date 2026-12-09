"""Límite de intentos fallidos con la clave de acceso.

Vive en memoria y por IP. No es un sistema de seguridad serio (no sobrevive a un
reinicio), pero frena el único ataque realista contra una clave de 43 caracteres:
probarla a lo bruto.

Con 10 fallos por cuarto de hora, probar un espacio de 2^256 deja de ser una
cuestión de tiempo y pasa a ser una cuestión de física.
"""

from __future__ import annotations

import threading
import time

VENTANA_SEGUNDOS = 15 * 60
MAX_FALLOS = 10

_fallos: dict[str, list[float]] = {}
_lock = threading.Lock()


def _vigentes(ip: str, ahora: float) -> list[float]:
    return [t for t in _fallos.get(ip, []) if ahora - t < VENTANA_SEGUNDOS]


def is_blocked(ip: str) -> bool:
    """¿Ha superado esta IP el número de fallos permitidos?"""
    ahora = time.monotonic()
    with _lock:
        vigentes = _vigentes(ip, ahora)
        _fallos[ip] = vigentes
        return len(vigentes) >= MAX_FALLOS


def register_failure(ip: str) -> None:
    """Apunta un intento fallido con clave incorrecta."""
    ahora = time.monotonic()
    with _lock:
        vigentes = _vigentes(ip, ahora)
        vigentes.append(ahora)
        _fallos[ip] = vigentes


def reset() -> None:
    """Olvida todos los fallos (lo usan las pruebas)."""
    with _lock:
        _fallos.clear()
