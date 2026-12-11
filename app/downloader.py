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

# Calidad del MP3. 192 kbps es el punto dulce: se nota poco la diferencia con
# 320 y ocupa casi la mitad.
AUDIO_BITRATE = "192"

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
    # La calidad va en el nombre para que dos calidades del mismo vídeo no se
    # pisen: sin esto, bajar 720p después de 144p se saltaba la descarga porque
    # el archivo "ya existía".
    suffix = f" {max_height}p" if max_height else ""
    info = _run_download(
        url,
        {
            "format": _video_format(max_height),
            "outtmpl": str(
                config.DOWNLOADS_DIR / f"%(title).140B [%(id)s]{suffix}.%(ext)s"
            ),
            "merge_output_format": "mp4",
        },
        on_progress,
    )
    return _output_path(info, fallback_ext="mp4")


def download_audio(url: str, on_progress: ProgressCallback) -> Path:
    """Descarga solo el audio y lo convierte a MP3."""
    info = _run_download(
        url,
        {
            "format": "bestaudio/best",
            "outtmpl": str(config.DOWNLOADS_DIR / "%(title).150B [%(id)s].%(ext)s"),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": AUDIO_BITRATE,
                }
            ],
        },
        on_progress,
    )
    return _output_path(info, fallback_ext="mp3")


def _run_download(
    url: str,
    extra_options: dict[str, Any],
    on_progress: ProgressCallback,
) -> dict[str, Any]:
    """Parte común de toda descarga: opciones fijas, ejecución y errores."""
    config.DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

    options = _base_options()
    options.update(
        {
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
    options.update(extra_options)

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as exc:
        raise translate(exc) from exc

    if not isinstance(info, dict):
        raise ContentUnavailableError("No se ha podido descargar. Inténtalo otra vez.")
    return info


def _output_path(info: dict[str, Any], fallback_ext: str | None = None) -> Path:
    """Ruta del archivo final.

    Tras un postprocesado (unir vídeo y audio, o convertir a MP3) el motor cambia
    el archivo de sitio y no siempre actualiza la ruta, así que se prueba también
    con la extensión de destino.
    """
    candidates = [info.get("filepath")]
    candidates += [
        item.get("filepath") for item in info.get("requested_downloads") or []
    ]

    for filepath in candidates:
        if not filepath:
            continue
        path = Path(filepath)
        if path.is_file():
            return path
        if fallback_ext:
            with_ext = path.with_suffix(f".{fallback_ext}")
            if with_ext.is_file():
                return with_ext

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

    # Instagram y Facebook no siempre dan "thumbnail", pero sí una lista de
    # miniaturas; la última suele ser la de más calidad.
    thumbnail = info.get("thumbnail")
    if not thumbnail:
        alternativas = info.get("thumbnails") or []
        if alternativas:
            thumbnail = alternativas[-1].get("url")

    return {
        "title": (info.get("title") or "").strip() or "Vídeo sin título",
        "thumbnail": thumbnail,
        "duration": int(duration) if duration else None,
        "duration_text": format_duration(duration),
        "uploader": info.get("uploader") or info.get("channel"),
        "video_heights": heights,
        "has_audio": has_audio,
        "is_live": bool(info.get("is_live")),
    }


# Restos que deja yt-dlp cuando una descarga se corta a medias.
RESTOS = {".part", ".ytdl", ".temp"}


def clean_leftovers(carpeta: Path) -> int:
    """Borra los restos de descargas interrumpidas.

    Se llama solo al arrancar: en ese momento no hay ninguna descarga en curso,
    así que cualquier `.part` es basura de una ejecución anterior. Sin esto, el
    disco se llena poco a poco con trozos de vídeos que nadie va a usar.
    """
    borrados = 0
    for ruta in carpeta.glob("*"):
        if ruta.is_file() and ruta.suffix.lower() in RESTOS:
            try:
                ruta.unlink()
            except OSError:
                continue
            borrados += 1
    return borrados
