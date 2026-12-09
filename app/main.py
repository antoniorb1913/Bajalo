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
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from app import config, cookies, downloader, engine, jobs, limits, security, storage
from app.errors import BajaloError, ContentUnavailableError

# Un año: si caducara a menudo, el usuario se quedaría fuera sin saber por qué.
COOKIE_MAX_AGE = 60 * 60 * 24 * 365


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    config.DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"\n  {config.APP_NAME} funcionando en {config.APP_URL}")
    print(f"  Las descargas van a: {config.DOWNLOADS_DIR}")
    print(f"  Clave de acceso: {security.access_token()}")
    print("  (solo se pide cuando se entra desde fuera de casa)")
    print("  Para cerrar, pulsa Ctrl+C o cierra esta ventana.\n")
    yield


app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, lifespan=lifespan)


@app.middleware("http")
async def puerta_de_acceso(request: Request, call_next):
    """Cierra la app con una clave cuando se entra desde fuera de casa.

    En local no se pide nada: no tendría sentido pedir una contraseña para usar
    tu propio ordenador.
    """
    if security.is_local_request(request) or security.is_public_path(request.url.path):
        return await call_next(request)

    # Detrás del túnel todos los clientes parecen 127.0.0.1; la IP real llega en
    # X-Forwarded-For (la pone Tailscale). Sin esto, un desconocido que fallara
    # diez veces dejaría bloqueados a todos los demás.
    reenviada = request.headers.get("x-forwarded-for", "")
    cliente = reenviada.split(",")[0].strip() or (
        request.client.host if request.client else "desconocido"
    )
    if limits.is_blocked(cliente):
        return JSONResponse(
            status_code=429,
            content={
                "ok": False,
                "error": "Demasiados intentos fallidos. Espera unos minutos e inténtalo otra vez.",
            },
        )

    token = security.access_token()

    enviada = request.query_params.get("t")
    if security.same_secret(enviada, token):
        # Se guarda la clave en una cookie y se limpia de la barra de direcciones,
        # para que no quede en el historial ni en una captura de pantalla.
        destino = request.url.remove_query_params("t")
        respuesta = RedirectResponse(url=str(destino), status_code=303)
        respuesta.set_cookie(
            "bajalo",
            token,
            max_age=COOKIE_MAX_AGE,
            httponly=True,
            secure=True,
            samesite="lax",
        )
        return respuesta

    if security.same_secret(request.cookies.get("bajalo"), token):
        return await call_next(request)

    limits.register_failure(cliente)
    return security.denied_response()


# El navegador no carga nada de fuera salvo las miniaturas de los vídeos.
_CSP = (
    "default-src 'self'; "
    "img-src 'self' data: https:; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'none'; "
    "form-action 'self'"
)


@app.middleware("http")
async def cabeceras_de_seguridad(request: Request, call_next):
    """Cabeceras que no cuestan nada y cierran las puertas de siempre.

    Va la última a propósito: así envuelve también las respuestas de la puerta
    de acceso (el 401) y no solo las del resto de la aplicación.
    """
    respuesta = await call_next(request)
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("Referrer-Policy", "same-origin")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Content-Security-Policy", _CSP)
    return respuesta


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


def _borrar_entregado(path: Path) -> None:
    """Borra el archivo del PC cuando ya ha viajado al dispositivo.

    Solo corre si la respuesta se envió entera: si el móvil corta la descarga a
    medias, la tarea no llega a ejecutarse y el archivo se queda, para poder
    reintentar sin volver a bajarlo de YouTube.
    """
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        print(f"  No se ha podido borrar {path.name}: {exc}")


@app.get("/api/jobs/{job_id}/file")
def job_file(job_id: str) -> FileResponse:
    """Entrega el archivo descargado. La ruta se resuelve aquí, nunca viene del cliente."""
    job = jobs.get(job_id)
    if job is None or not job.filename:
        raise ContentUnavailableError("Ese archivo todavía no está listo.")

    path = config.DOWNLOADS_DIR / Path(job.filename).name
    if not path.is_file():
        raise ContentUnavailableError("El archivo ya no está en el disco.")

    return FileResponse(
        path,
        filename=path.name,
        background=BackgroundTask(_borrar_entregado, path),
    )


@app.delete("/api/historial")
def limpiar_historial() -> dict[str, object]:
    """Vacía la lista de últimas descargas. No borra ningún archivo del disco."""
    storage.clear()
    return {"ok": True}


@app.get("/api/cookies")
def estado_cookies() -> dict[str, object]:
    """¿Hay cookies de sesión cargadas?"""
    return {"ok": True, **cookies.status()}


@app.post("/api/cookies")
async def subir_cookies(archivo: UploadFile = File(...)) -> dict[str, object]:  # noqa: B008
    """Recibe el cookies.txt exportado del navegador.

    Se lee con un tope de tamaño para no cargar en memoria un archivo enorme
    por error; la validación de contenido vive en `cookies.py`.
    """
    contenido = await archivo.read(cookies.MAX_BYTES + 1)
    tamano = cookies.save(contenido)
    return {"ok": True, "tamano": tamano}


@app.delete("/api/cookies")
def borrar_cookies() -> dict[str, object]:
    """Elimina las cookies guardadas."""
    cookies.delete()
    return {"ok": True}


@app.get("/api/motor")
def motor() -> dict[str, object]:
    """Versión instalada del motor y versión que está usando el servidor ahora."""
    return {
        "ok": True,
        "instalada": engine.installed_version(),
        "en_uso": yt_dlp.version.__version__,
    }


@app.post("/api/motor/actualizar")
def actualizar_motor() -> dict[str, object]:
    """Busca e instala la última versión del motor.

    La ruta es síncrona, así que FastAPI la ejecuta en su pool de hilos y las
    descargas en curso no se bloquean mientras pip trabaja.
    """
    version, cambio = engine.update()
    return {
        "ok": True,
        "version": version,
        "en_uso": yt_dlp.version.__version__,
        "reiniciar": cambio,
    }


@app.get("/api/historial")
def historial() -> dict[str, object]:
    """Últimas descargas y espacio libre, para la pantalla principal."""
    free = shutil.disk_usage(config.DOWNLOADS_DIR).free
    return {"ok": True, "descargas": storage.recent(15), "libre": free}


@app.post("/api/abrir-carpeta")
def abrir_carpeta(request: Request) -> dict[str, object]:
    """Abre el Explorador en la carpeta de descargas.

    Solo tiene sentido cuando el servidor y el usuario están en el mismo PC, así
    que se exige que el `Host` sea local y que el cliente también lo sea.
    """
    cliente = request.client.host if request.client else ""
    if not security.is_local_request(request) or cliente not in security.LOCAL_HOSTS:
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
