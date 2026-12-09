"""Validación de los enlaces de entrada.

Solo se aceptan enlaces de las tres plataformas soportadas. No es una app de
descargas genérica, y aceptar cualquier URL abriría la puerta a SSRF: el motor
haría peticiones a donde le dijeran.
"""

from __future__ import annotations

from urllib.parse import urlsplit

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
