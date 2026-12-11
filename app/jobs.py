"""Gestor de las descargas en curso.

Cada descarga corre en un hilo propio y publica su estado en memoria. La interfaz
lo consulta por HTTP: para una barra de progreso no hace falta WebSocket, y así
funciona igual detrás de un túnel sin configurar nada.

El estado vive en memoria a propósito: si el servidor se reinicia, las descargas
en curso se pierden y la interfaz lo dirá. Los archivos ya descargados siguen en
disco y quedan apuntados en el historial.
"""

from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from app import downloader, logs, storage
from app.errors import BajaloError

# Un PC de casa no es un servidor: dos descargas a la vez es más que suficiente.
MAX_CONCURRENT = 2

Mode = Literal["video", "audio"]


@dataclass
class Job:
    id: str
    url: str
    mode: Mode
    platform: str
    quality: int | None
    device: str = ""
    status: str = "queued"
    percent: float = 0.0
    speed: str | None = None
    eta: int | None = None
    stage: str = "En cola"
    filename: str | None = None
    error: str | None = None
    created_at: float = field(default_factory=time.time)

    def snapshot(self) -> dict[str, Any]:
        """Lo que se envía a la interfaz. Nada de rutas internas del disco."""
        return {
            "id": self.id,
            "mode": self.mode,
            "status": self.status,
            "percent": round(self.percent, 1),
            "speed": self.speed,
            "eta": self.eta,
            "stage": self.stage,
            "filename": self.filename,
            "error": self.error,
            "finished": self.status in {"done", "error"},
        }


_jobs: dict[str, Job] = {}
_lock = threading.Lock()
_executor = ThreadPoolExecutor(
    max_workers=MAX_CONCURRENT, thread_name_prefix="descarga"
)

# Fallos seguidos. Cuando el motor se rompe (yt-dlp y las plataformas cambian a
# menudo), el usuario ve errores sueltos y no sabe qué hacer; a partir del tercero
# se le dice, en el propio mensaje, que pulse "Actualizar".
_fallos_seguidos = 0

AVISO_MOTOR = " Si sigue pasando, pulsa «Actualizar» en la parte de abajo."


def consecutive_failures() -> int:
    """Cuántas descargas han fallado seguidas."""
    return _fallos_seguidos


def _anotar_fallo() -> None:
    global _fallos_seguidos
    _fallos_seguidos += 1


def _anotar_acierto() -> None:
    global _fallos_seguidos
    _fallos_seguidos = 0


def create(
    url: str,
    platform: str,
    quality: int | None,
    mode: Mode = "video",
    device: str = "",
) -> Job:
    """Registra una descarga y la pone en marcha."""
    job = Job(
        id=uuid.uuid4().hex[:12],
        url=url,
        mode=mode,
        platform=platform,
        quality=quality,
        device=device,
    )
    with _lock:
        _jobs[job.id] = job
    _executor.submit(_run, job)
    return job


def get(job_id: str) -> Job | None:
    with _lock:
        return _jobs.get(job_id)


def _update(job: Job, **changes: Any) -> None:
    with _lock:
        for key, value in changes.items():
            setattr(job, key, value)


def format_speed(bytes_per_second: float | None) -> str | None:
    """Velocidad en formato humano y en español ('14,3 MB/s').

    No se usa el texto que prepara yt-dlp (`_speed_str`): trae códigos de color
    de consola incrustados y en la página se ven como caracteres basura.
    """
    if not bytes_per_second or bytes_per_second <= 0:
        return None

    megabytes = bytes_per_second / (1024 * 1024)
    if megabytes >= 1:
        return f"{megabytes:.1f} MB/s".replace(".", ",")

    kilobytes = bytes_per_second / 1024
    if kilobytes >= 1:
        return f"{kilobytes:.0f} KB/s"

    return f"{bytes_per_second:.0f} B/s"


def _on_progress(job: Job, data: dict[str, Any]) -> None:
    """Se llama desde el hilo de descarga de yt-dlp."""
    status = data.get("status")

    if status == "downloading":
        total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
        downloaded = data.get("downloaded_bytes") or 0
        percent = (downloaded / total * 100) if total else 0.0
        info = data.get("info_dict") or {}
        stage = (
            "Descargando el audio…"
            if info.get("vcodec") == "none"
            else "Descargando el vídeo…"
        )
        _update(
            job,
            status="downloading",
            stage=stage,
            percent=percent,
            speed=format_speed(data.get("speed")),
            eta=data.get("eta"),
        )
    elif status == "finished":
        _update(
            job, percent=100.0, stage="Preparando el archivo…", speed=None, eta=None
        )
    elif status == "started":
        # Hooks de postprocesado: aquí es donde ffmpeg une o convierte.
        _update(job, stage="Convirtiendo…", percent=100.0, speed=None, eta=None)


def _run(job: Job) -> None:
    _update(job, status="downloading", stage="Conectando…")
    registro = logs.log()
    registro.info(
        "Descarga %s empieza: %s (%s, %s)",
        job.id,
        job.url,
        job.mode,
        f"{job.quality}p" if job.quality else "la mejor",
    )

    try:
        if job.mode == "audio":
            path = downloader.download_audio(
                job.url, lambda data: _on_progress(job, data)
            )
        else:
            path = downloader.download_video(
                job.url, job.quality, lambda data: _on_progress(job, data)
            )
    except BajaloError as exc:
        registro.warning("Descarga %s falló: %s", job.id, exc.message)
        _anotar_fallo()
        _update(
            job,
            status="error",
            stage="Error",
            error=exc.message + (AVISO_MOTOR if _fallos_seguidos >= 3 else ""),
            speed=None,
            eta=None,
        )
        return
    except Exception:  # noqa: BLE001 - red de seguridad: el usuario nunca ve un traceback
        registro.exception("Descarga %s falló de forma inesperada", job.id)
        _anotar_fallo()
        _update(
            job,
            status="error",
            stage="Error",
            error="No se ha podido descargar. Inténtalo otra vez."
            + (AVISO_MOTOR if _fallos_seguidos >= 3 else ""),
            speed=None,
            eta=None,
        )
        return

    filename = Path(path).name
    try:
        size = Path(path).stat().st_size
    except OSError:
        size = 0
    storage.add(
        filename=filename,
        size=size,
        mode=job.mode,
        platform=job.platform,
        device=job.device,
    )

    registro.info("Descarga %s terminada: %s (%d KB)", job.id, filename, size // 1024)
    _anotar_acierto()
    _update(job, status="done", stage="Listo", percent=100.0, filename=filename)


def delete(job_id: str) -> None:
    """Olvida un trabajo terminado. El archivo descargado no se toca."""
    with _lock:
        _jobs.pop(job_id, None)
