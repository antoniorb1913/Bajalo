"""Genera los iconos de la PWA sin dependencias externas.

Se dibujan a mano (con un pequeño codificador PNG) porque añadir Pillow solo para
tres imágenes no se justifica. Ejecutar con:

    python tools/make_icons.py

Escribe en `web/icons/`:
  - icon-192.png       icono normal, esquinas redondeadas y fondo transparente
  - icon-512.png       el mismo, en grande
  - maskable-512.png   fondo a sangre y dibujo reducido, para Android adaptativo
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

AZUL = (47, 91, 234)
BLANCO = (255, 255, 255)

# Submuestras por eje: 4x4 = 16 muestras por píxel, suficiente para que los
# bordes no salgan con dientes de sierra.
MUESTRAS = 4

ICONS_DIR = Path(__file__).resolve().parent.parent / "web" / "icons"


def _rectangulo_redondeado(px: float, py: float, media: float, radio: float) -> float:
    qx = abs(px) - (media - radio)
    qy = abs(py) - (media - radio)
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - radio


def _en_triangulo(
    px: float,
    py: float,
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
) -> bool:
    def signo(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])

    d1 = signo((px, py), a, b)
    d2 = signo((px, py), b, c)
    d3 = signo((px, py), c, a)
    negativo = d1 < 0 or d2 < 0 or d3 < 0
    positivo = d1 > 0 or d2 > 0 or d3 > 0
    return not (negativo and positivo)


def _flecha(x: float, y: float, escala: float) -> bool:
    """Flecha de descarga: mango, cabeza y línea de suelo."""
    x /= escala
    y /= escala

    if abs(x) <= 0.062 and -0.40 <= y <= 0.02:
        return True
    if _en_triangulo(x, y, (-0.24, 0.00), (0.24, 0.00), (0.0, 0.31)):
        return True
    # Línea de suelo con extremos redondeados.
    if abs(y - 0.43) <= 0.048 and abs(x) <= 0.29:
        return True
    for borde in (-0.29, 0.29):
        if math.hypot(x - borde, y - 0.43) <= 0.048:
            return True
    return False


def _pixel(x: float, y: float, maskable: bool) -> tuple[int, int, int, int]:
    """Color de un punto, en coordenadas -0.5..0.5."""
    if maskable:
        fondo = True
        escala = 0.72
    else:
        fondo = _rectangulo_redondeado(x, y, 0.5, 0.22) <= 0.0
        escala = 1.0

    if not fondo:
        return (0, 0, 0, 0)
    if _flecha(x, y, escala):
        return (*BLANCO, 255)
    return (*AZUL, 255)


def _imagen(size: int, maskable: bool) -> bytes:
    filas = bytearray()
    paso = 1.0 / (size * MUESTRAS)

    for py in range(size):
        filas.append(0)  # filtro "none" de PNG
        for px in range(size):
            r = g = b = a = 0
            for sy in range(MUESTRAS):
                for sx in range(MUESTRAS):
                    x = (px * MUESTRAS + sx + 0.5) * paso - 0.5
                    y = (py * MUESTRAS + sy + 0.5) * paso - 0.5
                    pr, pg, pb, pa = _pixel(x, y, maskable)
                    r += pr * pa
                    g += pg * pa
                    b += pb * pa
                    a += pa
            if a == 0:
                filas.extend((0, 0, 0, 0))
            else:
                # Media ponderada por alfa, para que los bordes no se ensucien.
                filas.extend((r // a, g // a, b // a, a // (MUESTRAS * MUESTRAS)))
    return bytes(filas)


def _png(size: int, pixels: bytes) -> bytes:
    def trozo(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    cabecera = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + trozo(b"IHDR", cabecera)
        + trozo(b"IDAT", zlib.compress(pixels, 9))
        + trozo(b"IEND", b"")
    )


def _ico(png: bytes, lado: int = 256) -> bytes:
    """Envuelve un PNG cuadrado en un ICO.

    Windows acepta PNG dentro de ICO desde Vista, así que no hay que convertir
    a mapa de bits: sirve el mismo dibujo que ya tenemos.
    """
    cabecera = struct.pack("<HHH", 0, 1, 1)  # reservado, tipo icono, 1 imagen
    # Ancho/alto 0 significan 256. Planos 1, 32 bits por píxel.
    entrada = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 6 + 16)
    return cabecera + entrada + png


def main() -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    for size, maskable, nombre in (
        (192, False, "icon-192.png"),
        (512, False, "icon-512.png"),
        (512, True, "maskable-512.png"),
    ):
        destino = ICONS_DIR / nombre
        destino.write_bytes(_png(size, _imagen(size, maskable)))
        print(f"escrito {destino.relative_to(ICONS_DIR.parent.parent)}")

    # Icono para los accesos directos de Windows.
    icono = ICONS_DIR / "bajalo.ico"
    icono.write_bytes(_ico(_png(256, _imagen(256, False))))
    print(f"escrito {icono.relative_to(ICONS_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
