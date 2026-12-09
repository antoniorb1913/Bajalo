"""Errores de Bájalo, ya traducidos a lenguaje humano.

El usuario final no debe ver nunca un mensaje de yt-dlp, un código HTTP ni un
traceback. Aquí se decide una sola vez qué se le cuenta y con qué palabras.
"""

from __future__ import annotations


class BajaloError(Exception):
    """Error con un mensaje listo para mostrar y su código HTTP asociado."""

    status = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidLinkError(BajaloError):
    status = 400


class UnsupportedSiteError(BajaloError):
    status = 400


class ContentUnavailableError(BajaloError):
    status = 404


class VerificationRequiredError(BajaloError):
    status = 403


class NetworkError(BajaloError):
    status = 502


class MotorError(BajaloError):
    status = 500


# Traducciones de los mensajes en inglés que devuelve el motor.
# El orden importa: lo específico va antes que lo genérico.
_HINTS: tuple[tuple[tuple[str, ...], str, type[BajaloError]], ...] = (
    (
        ("does not pass filter",),
        "Esto es un directo. Espera a que termine para descargarlo.",
        ContentUnavailableError,
    ),
    (
        ("private video", "this video is private", "contenido privado"),
        "Ese contenido es privado y no se puede descargar.",
        ContentUnavailableError,
    ),
    (
        ("age-restricted", "confirm your age", "inappropriate for some users"),
        "Ese vídeo tiene restricción de edad y necesita sesión iniciada.",
        VerificationRequiredError,
    ),
    (
        ("not a bot", "sign in to confirm"),
        "La plataforma está pidiendo verificación. Inténtalo dentro de un rato.",
        VerificationRequiredError,
    ),
    (
        ("not available in your country", "geo restricted", "geo-restricted"),
        "Ese vídeo no está disponible en tu país.",
        ContentUnavailableError,
    ),
    (
        (
            "login required",
            "rate-limit",
            "rate limit",
            "too many requests",
            "http error 429",
        ),
        "La plataforma está limitando las peticiones. Espera unos minutos.",
        VerificationRequiredError,
    ),
    (
        (
            "video unavailable",
            "this video is unavailable",
            "no longer available",
            "removed by",
        ),
        "Ese vídeo ya no está disponible.",
        ContentUnavailableError,
    ),
    (
        ("unsupported url",),
        "Ese enlace no es de YouTube, Instagram o Facebook.",
        UnsupportedSiteError,
    ),
    (
        ("http error 404", "not found"),
        "Ese vídeo no existe o el enlace está mal.",
        ContentUnavailableError,
    ),
    (
        ("timed out", "timeout", "temporary failure", "connection", "getaddrinfo"),
        "No se ha podido conectar. Revisa la conexión e inténtalo otra vez.",
        NetworkError,
    ),
)


def translate(exc: Exception) -> BajaloError:
    """Convierte un error técnico del motor en un mensaje que se entienda."""
    text = str(exc).lower()
    for needles, message, error_cls in _HINTS:
        if any(needle in text for needle in needles):
            return error_cls(message)
    return MotorError("No se ha podido leer ese enlace. Inténtalo otra vez.")
