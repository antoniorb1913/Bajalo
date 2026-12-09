"""Punto de entrada HTTP de Bájalo.

Las rutas solo validan, delegan en la capa correspondiente y responden.
La lógica de descarga no vive aquí.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import yt_dlp
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config, downloader, jobs, security, storage
from app.errors import BajaloError, ContentUnavailableError

# Desde el propio ordenador. Si algún día la app se abre por un túnel, el Host
# deja de ser local y esta función se cierra sola.
_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    config.DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"\n  {config.APP_NAME} funcionando en {config.APP_URL}")
    print(f"  Las descargas van a: {config.DOWNLOADS_DIR}")
    print("  Para cerrar, pulsa Ctrl+C o cierra esta ventana.\n")
    yield


app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, lifespan=lifespan)


class InfoRequest(BaseModel):
    url: str = Field(min_length=1, max_length=security.MAX_URL_LENGTH)


class DownloadRequest(BaseModel):
    url: str = Field(min_length=1, max_length=security.MAX_URL_LENGTH)
    mode: Literal["video", "audio"] = "video"
    quality: int | None = Field(default=None, ge=144, le=4320)


@app.exception_handler(BajaloError)
async def bajalo_error_handler(_: Request, exc: BajaloError) -> JSONResponse:
    """Todos los errores de negocio salen con la misma forma: {ok, error}."""
    return JSONResponse(
        status_code=exc.status, content={"ok": False, "error": exc.message}
    )


@app.get("/api/salud")
def health() -> dict[str, object]:
    """Comprobación rápida de que el servidor y sus herramientas están operativos."""
    return {
        "ok": True,
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "yt_dlp": yt_dlp.version.__version__,
        "ffmpeg": shutil.which("ffmpeg") is not None,
    }


@app.post("/api/info")
def link_info(payload: InfoRequest) -> dict[str, object]:
    """Lee los metadatos de un enlace. No descarga el archivo."""
    platform, url = security.parse_link(payload.url)
    return {"ok": True, "platform": platform, **downloader.probe(url)}


@app.post("/api/download")
def start_download(payload: DownloadRequest) -> dict[str, object]:
    """Pone una descarga en marcha y devuelve su identificador."""
    platform, url = security.parse_link(payload.url)
    # La calidad solo tiene sentido en vídeo; en audio se ignora aunque llegue.
    quality = payload.quality if payload.mode == "video" else None
    job = jobs.create(url, platform, quality, payload.mode)
    return {"ok": True, "job_id": job.id, "platform": platform}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str) -> dict[str, object]:
    """Estado actual de una descarga. La interfaz pregunta cada poco."""
    job = jobs.get(job_id)
    if job is None:
        raise ContentUnavailableError("Esa descarga ya no existe. Empieza otra.")
    return {"ok": True, **job.snapshot()}


@app.get("/api/jobs/{job_id}/file")
def job_file(job_id: str) -> FileResponse:
    """Entrega el archivo descargado. La ruta se resuelve aquí, nunca viene del cliente."""
    job = jobs.get(job_id)
    if job is None or not job.filename:
        raise ContentUnavailableError("Ese archivo todavía no está listo.")

    path = config.DOWNLOADS_DIR / Path(job.filename).name
    if not path.is_file():
        raise ContentUnavailableError("El archivo ya no está en el disco.")
    return FileResponse(path, filename=path.name)


@app.get("/api/historial")
def historial() -> dict[str, object]:
    """Últimas descargas y espacio libre, para la pantalla principal."""
    free = shutil.disk_usage(config.DOWNLOADS_DIR).free
    return {"ok": True, "descargas": storage.recent(15), "libre": free}


@app.post("/api/abrir-carpeta")
def abrir_carpeta(request: Request) -> dict[str, object]:
    """Abre el Explorador en la carpeta de descargas.

    Solo tiene sentido cuando el servidor y el usuario están en el mismo PC, así
    que se exige que tanto el cliente como la URL sean locales. Con un túnel de
    por medio, el Host deja de ser local y esta ruta queda cerrada.
    """
    host = (request.headers.get("host") or "").split(":")[0].lower()
    cliente = request.client.host if request.client else ""
    if cliente not in _LOCAL_HOSTS or host not in _LOCAL_HOSTS:
        raise ContentUnavailableError(
            "Esa opción solo funciona desde el propio ordenador."
        )
    if sys.platform != "win32":
        raise ContentUnavailableError("Esa opción solo está disponible en Windows.")

    # Argumentos fijos y sin shell: no hay nada que inyectar.
    subprocess.Popen(["explorer", str(config.DOWNLOADS_DIR)])
    return {"ok": True}


# El frontend se sirve desde el mismo proceso: sin CDN, sin dependencias externas.
app.mount("/", StaticFiles(directory=config.WEB_DIR, html=True), name="web")
