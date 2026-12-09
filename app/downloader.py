"""Única capa que habla con yt-dlp.

Si algún día cambia el motor de descarga, se cambia aquí y el resto del proyecto
no se entera.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import yt_dlp
from yt_dlp.utils import match_filter_func

from app import config
from app.errors import ContentUnavailableError, MotorError, translate

# Un enlace que tarda más de esto en resolverse se considera caído.
SOCKET_TIMEOUT = 20

ProgressCallback = Callable[[dict[str, Any]], None]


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


def _video_format(max_height: int | None) -> str:
    """Preferimos H.264 en MP4: es el códec que reproduce cualquier móvil.

    YouTube sirve AV1 y VP9 en MP4, y un móvil de hace años puede atragantarse
    con ellos. Por eso H.264 va primero y el resto queda como respaldo: es mejor
    un archivo que se vea en cualquier sitio que uno más moderno que no abra.
    El respaldo importa cuando se pide una altura que solo existe en otros códecs
    (por ejemplo 2160p, que en H.264 no existe).
    """
    if max_height:
        return (
            f"bv*[height<={max_height}][vcodec^=avc1]+ba[ext=m4a]"
            f"/bv*[height<={max_height}][ext=mp4]+ba[ext=m4a]"
            f"/bv*[height<={max_height}]+ba"
            f"/b[height<={max_height}]"
            f"/b"
        )
    return "bv*[vcodec^=avc1]+ba[ext=m4a]/bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b"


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


def download_video(
    url: str, max_height: int | None, on_progress: ProgressCallback
) -> Path:
    """Descarga el vídeo en MP4 y devuelve la ruta del archivo final."""
    config.DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

    # La calidad va en el nombre para que dos calidades del mismo vídeo no se
    # pisen: sin esto, bajar 720p después de 144p se saltaba la descarga porque
    # el archivo "ya existía".
    suffix = f" {max_height}p" if max_height else ""

    options = _base_options()
    options.update(
        {
            "format": _video_format(max_height),
            "outtmpl": str(
                config.DOWNLOADS_DIR / f"%(title).140B [%(id)s]{suffix}.%(ext)s"
            ),
            "merge_output_format": "mp4",
            "windowsfilenames": True,
            "progress_hooks": [on_progress],
            "postprocessor_hooks": [on_progress],
            # Los directos se rechazan antes de empezar: descargar uno en curso
            # no es lo que el usuario espera al pulsar "descargar".
            "match_filter": match_filter_func("!is_live"),
            "retries": 3,
            "fragment_retries": 3,
            "overwrites": False,
        }
    )

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as exc:
        raise translate(exc) from exc

    if not isinstance(info, dict):
        raise ContentUnavailableError("No se ha podido descargar ese vídeo.")
    return _output_path(info)


def _output_path(info: dict[str, Any]) -> Path:
    for item in info.get("requested_downloads") or []:
        filepath = item.get("filepath")
        if filepath:
            return Path(filepath)
    raise MotorError("La descarga ha terminado pero no se encuentra el archivo.")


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
