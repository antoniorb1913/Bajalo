"""Pruebas de la validación de enlaces y de la puerta de acceso."""

from __future__ import annotations

import pytest

from app.errors import InvalidLinkError, UnsupportedSiteError
from app.limits import is_blocked, register_failure, reset
from app.security import MAX_URL_LENGTH, is_public_path, parse_link


@pytest.mark.parametrize(
    ("url", "esperado"),
    [
        ("https://www.youtube.com/watch?v=aqz-KE-bpKQ", "youtube"),
        ("https://youtube.com/shorts/aqz-KE-bpKQ", "youtube"),
        ("https://youtu.be/aqz-KE-bpKQ", "youtube"),
        ("https://m.youtube.com/watch?v=aqz-KE-bpKQ", "youtube"),
        ("https://www.instagram.com/reel/abc123/", "instagram"),
        ("https://www.instagram.com/p/abc123/", "instagram"),
        ("https://www.facebook.com/watch/?v=123", "facebook"),
        ("https://fb.watch/abc123/", "facebook"),
    ],
)
def test_plataformas_reconocidas(url: str, esperado: str) -> None:
    plataforma, _ = parse_link(url)
    assert plataforma == esperado


def test_anade_esquema_si_falta() -> None:
    _, url = parse_link("youtube.com/watch?v=abc")
    assert url.startswith("https://")


@pytest.mark.parametrize(
    "url",
    [
        "https://vimeo.com/123",
        "https://youtube.com.evil.example/watch",
        "https://evil-youtube.com/watch",
        "https://notyoutube.com/watch",
    ],
)
def test_sitios_no_soportados(url: str) -> None:
    with pytest.raises(UnsupportedSiteError):
        parse_link(url)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "https://",
        "ftp://youtube.com/watch",
        "https://usuario:clave@youtube.com/watch",
    ],
)
def test_enlaces_invalidos(url: str) -> None:
    with pytest.raises((InvalidLinkError, UnsupportedSiteError)):
        parse_link(url)


def test_enlace_demasiado_largo() -> None:
    with pytest.raises(InvalidLinkError):
        parse_link("https://youtube.com/watch?v=" + "a" * MAX_URL_LENGTH)


@pytest.mark.parametrize(
    ("ruta", "publica"),
    [
        ("/manifest.webmanifest", True),
        ("/sw.js", True),
        ("/styles.css", True),
        ("/app.js", True),
        ("/icons/icon-192.png", True),
        # La página es pública a propósito: Android la descarga para fabricar la
        # app, y si devuelve 401 la fabricación se queda a medias.
        ("/", True),
        ("/index.html", True),
        ("/api/salud", False),
        ("/api/download", False),
        ("/ajustes.html", False),
    ],
)
def test_archivos_publicos(ruta: str, publica: bool) -> None:
    assert is_public_path(ruta) is publica


def test_limite_de_intentos() -> None:
    reset()
    ip = "203.0.113.9"

    for _ in range(9):
        register_failure(ip)
    assert is_blocked(ip) is False

    register_failure(ip)
    assert is_blocked(ip) is True

    reset()
    assert is_blocked(ip) is False
