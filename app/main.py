"""Punto de entrada HTTP de Bájalo.

Las rutas solo validan, delegan en la capa correspondiente y responden.
La lógica de descarga no vive aquí.
"""

from __future__ import annotations

import shutil
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import yt_dlp
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config, downloader, security
from app.errors import BajaloError


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    print(f"\n  {config.APP_NAME} funcionando en {config.APP_URL}")
    print("  Para cerrar, pulsa Ctrl+C o cierra esta ventana.\n")
    yield


app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, lifespan=lifespan)


class InfoRequest(BaseModel):
    url: str = Field(min_length=1, max_length=security.MAX_URL_LENGTH)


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


# El frontend se sirve desde el mismo proceso: sin CDN, sin dependencias externas.
app.mount("/", StaticFiles(directory=config.WEB_DIR, html=True), name="web")
