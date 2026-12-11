"""Validación de los enlaces de entrada y puerta de acceso a la aplicación.

Solo se aceptan enlaces de las tres plataformas soportadas. No es una app de
descargas genérica, y aceptar cualquier URL abriría la puerta a SSRF: el motor
haría peticiones a donde le dijeran.

Aquí vive también la clave de acceso: en casa no se pide nada, pero en cuanto la
app se abre por un túnel (con su dominio público en el `Host`) todo exige la
clave, salvo la propia pantalla de acceso.
"""

from __future__ import annotations

import os
import secrets
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.responses import HTMLResponse

from app import config
from app.errors import InvalidLinkError, UnsupportedSiteError

MAX_URL_LENGTH = 2048

# Dominios exactos admitidos, por plataforma.
_PLATFORM_HOSTS: dict[str, tuple[str, ...]] = {
    "youtube": ("youtu.be", "youtube-nocookie.com"),
    "instagram": ("instagr.am",),
    "facebook": ("fb.watch", "fb.com"),
}

# Dominios de los que también se aceptan subdominios (m.youtube.com, web.facebook.com...).
_SUBDOMAIN_ROOTS: dict[str, str] = {
    "youtube.com": "youtube",
    "youtube-nocookie.com": "youtube",
    "instagram.com": "instagram",
    "facebook.com": "facebook",
}

# Hosts que cuentan como "el propio ordenador".
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "[::1]"})


def _platform_for(host: str) -> str | None:
    for root, platform in _SUBDOMAIN_ROOTS.items():
        if host == root or host.endswith("." + root):
            return platform
    for platform, hosts in _PLATFORM_HOSTS.items():
        if host in hosts:
            return platform
    return None


def parse_link(raw: str) -> tuple[str, str]:
    """Devuelve (plataforma, enlace normalizado) o lanza un error en español."""
    url = raw.strip()
    if not url:
        raise InvalidLinkError("Pega un enlace para continuar.")
    if len(url) > MAX_URL_LENGTH:
        raise InvalidLinkError("Ese enlace es demasiado largo.")

    # La gente copia "youtube.com/..." sin el https. Se lo ponemos nosotros.
    if "://" not in url:
        url = "https://" + url

    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower().removeprefix("www.")
    except ValueError as exc:
        raise InvalidLinkError("Ese enlace no es válido.") from exc

    if parts.scheme not in {"http", "https"} or not host:
        raise InvalidLinkError("Ese enlace no es válido.")
    if parts.username or parts.password:
        raise InvalidLinkError("Ese enlace no es válido.")

    platform = _platform_for(host)
    if platform is None:
        raise UnsupportedSiteError(
            "Solo se pueden descargar enlaces de YouTube, Instagram o Facebook."
        )
    return platform, url


# --- Puerta de acceso --------------------------------------------------------


def host_of(request: Request) -> str:
    """Host de la petición, sin puerto y en minúsculas."""
    return (request.headers.get("host") or "").split(":")[0].lower()


def is_local_request(request: Request) -> bool:
    """¿La petición entra por el propio ordenador?

    Se mira el `Host` y no la IP del cliente a propósito: con un túnel de por
    medio, el cliente siempre parece local, porque el túnel conecta desde
    127.0.0.1. El `Host` sí conserva el dominio público.
    """
    return host_of(request) in LOCAL_HOSTS


def is_public_path(path: str) -> bool:
    """Archivos que se sirven sin clave.

    Son los que el navegador necesita para decidir si la app es instalable,
    instalar el service worker **y fabricar la app** (Android descarga la página
    de inicio para generarla; si esa página devuelve 401, la fabricación falla a
    medias y la app se queda sin cosas como el menú de compartir).

    No hay nada sensible: es la página vacía, el manifest, el service worker, el
    CSS, el JS de la interfaz y los iconos. Los datos siguen en `/api/*`, que sí
    pide la clave.
    """
    if path in {
        "/",
        "/index.html",
        "/manifest.webmanifest",
        "/sw.js",
        "/styles.css",
        "/app.js",
        "/sin-conexion.html",
    }:
        return True
    return path.startswith("/icons/")


def access_token() -> str:
    """Clave de acceso: de `BAJALO_TOKEN` o generada la primera vez."""
    from_env = os.getenv("BAJALO_TOKEN")
    if from_env:
        return from_env

    if config.TOKEN_FILE.exists():
        saved = config.TOKEN_FILE.read_text(encoding="utf-8").strip()
        if saved:
            return saved

    token = secrets.token_urlsafe(32)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.TOKEN_FILE.write_text(token, encoding="utf-8")
    return token


def same_secret(value: str | None, expected: str) -> bool:
    """Comparación en tiempo constante: no se filtra la clave por el tiempo."""
    if not value:
        return False
    return secrets.compare_digest(value.encode(), expected.encode())


_DENIED_HTML = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bájalo — acceso privado</title>
</head>
<body style="margin:0;min-height:100dvh;display:grid;place-items:center;background:#eef2fa;
font-family:system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;padding:24px">
  <div style="max-width:440px;background:#fff;border-radius:22px;padding:36px 26px;
  box-shadow:0 20px 45px rgba(15,23,42,.10);text-align:center">
    <div style="font-size:2.2rem;line-height:1;color:#2f5bea">&#8681;</div>
    <h1 style="margin:14px 0 10px;font-size:1.45rem;color:#0f172a">Acceso privado</h1>
    <p style="margin:0;color:#5b6577;line-height:1.6">
      Esta aplicación es de uso personal. Para entrar hace falta el enlace de
      acceso. Pídeselo a quien la instaló.
    </p>
  </div>
</body>
</html>
"""


def denied_response() -> HTMLResponse:
    """Pantalla que ve quien llega sin la clave."""
    return HTMLResponse(_DENIED_HTML, status_code=401)
