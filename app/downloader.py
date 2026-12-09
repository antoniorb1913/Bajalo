"""Única capa que habla con yt-dlp.

Si algún día cambia el motor de descarga, se cambia aquí y el resto del proyecto
no se entera.
"""

from __future__ import annotations

from typing import Any

import yt_dlp

from app import config
from app.errors import MotorError, translate

# Un enlace que tarda más de esto en resolverse se considera caído.
SOCKET_TIMEOUT = 20


def _base_options() -> dict[str, Any]:
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "nocolor": True,
        "noplaylist": True,
        "socket_timeout": SOCKET_TIMEOUT,
        "nocheckcertificate": False,
        # Sin caché en disco: no queremos escribir fuera del proyecto.
        "cachedir": False,
    }
    if config.COOKIES_FILE.exists():
        options["cookiefile"] = str(config.COOKIES_FILE)
    return options


def probe(url: str) -> dict[str, Any]:
    """Lee los metadatos de un enlace sin descargar el archivo."""
    try:
        with yt_dlp.YoutubeDL(_base_options()) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise translate(exc) from exc

    if not isinstance(info, dict):
        raise MotorError("No se ha podido leer ese enlace. Inténtalo otra vez.")
    return _summarize(info)


def format_duration(seconds: float | None) -> str | None:
    """Convierte 245 segundos en '4:05' y 3725 en '1:02:05'."""
    if not seconds:
        return None
    total = int(seconds)
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _summarize(info: dict[str, Any]) -> dict[str, Any]:
    """Reduce la respuesta cruda del motor a lo que la interfaz necesita."""
    formats = [item for item in info.get("formats") or [] if isinstance(item, dict)]
    # Los "storyboards" de YouTube son tiras de miniaturas: traen altura, pero no
    # son vídeo. Se descartan por no tener códec de vídeo.
    heights = sorted(
        {
            int(item["height"])
            for item in formats
            if item.get("height") and item.get("vcodec") != "none"
        },
        reverse=True,
    )

    if formats:
        has_audio = any(item.get("acodec") not in (None, "none") for item in formats)
    else:
        has_audio = info.get("acodec") != "none"

    duration = info.get("duration")
    return {
        "title": (info.get("title") or "").strip() or "Vídeo sin título",
        "thumbnail": info.get("thumbnail"),
        "duration": int(duration) if duration else None,
        "duration_text": format_duration(duration),
        "uploader": info.get("uploader") or info.get("channel"),
        "video_heights": heights,
        "has_audio": has_audio,
        "is_live": bool(info.get("is_live")),
    }
