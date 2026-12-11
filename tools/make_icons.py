"""Genera los iconos de la PWA a partir del logo, sin dependencias externas.

El logo vive en `tools/logo.png` (1024x1024, PNG de 8 bits en RGB). Este script lo
lee con un decodificador PNG mínimo, lo reduce con un filtro de área y redondea
las esquinas. Se hace así, y no con Pillow, porque añadir una librería de imágenes
solo para generar cuatro archivos no se justifica.

Ejecutar con:

    python tools/make_icons.py

Escribe en `web/icons/`:
  - icon-192.png       icono normal, esquinas redondeadas y fondo transparente
  - icon-512.png       el mismo, en grande
  - maskable-512.png   cuadrado a sangre, para el icono adaptativo de Android
  - bajalo.ico         icono de los accesos directos de Windows
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LOGO = RAIZ / "tools" / "logo.png"
ICONS_DIR = RAIZ / "web" / "icons"

# Radio de las esquinas, en proporción al lado (el mismo aire que el icono anterior).
RADIO = 0.22
MUESTRAS = 4


# --- Lectura del PNG --------------------------------------------------------


def _leer_png(ruta: Path) -> tuple[int, int, list[bytes]]:
    """Devuelve (ancho, alto, filas RGB). Solo admite el caso que usamos."""
    datos = ruta.read_bytes()
    if datos[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{ruta.name} no es un PNG.")

    pos = 8
    ancho = alto = 0
    comprimido = bytearray()

    while pos < len(datos):
        largo = struct.unpack(">I", datos[pos : pos + 4])[0]
        tipo = datos[pos + 4 : pos + 8]
        cuerpo = datos[pos + 8 : pos + 8 + largo]
        pos += 12 + largo

        if tipo == b"IHDR":
            ancho, alto, bits, color, _, _, entrelazado = struct.unpack(
                ">IIBBBBB", cuerpo
            )
            if bits != 8 or color != 2 or entrelazado != 0:
                raise SystemExit(
                    "El logo debe ser un PNG de 8 bits, en color RGB y sin entrelazar."
                )
        elif tipo == b"IDAT":
            comprimido += cuerpo
        elif tipo == b"IEND":
            break

    crudo = zlib.decompress(bytes(comprimido))
    canales = 3
    ancho_fila = ancho * canales
    filas: list[bytes] = []
    anterior = bytearray(ancho_fila)
    i = 0

    for _ in range(alto):
        filtro = crudo[i]
        i += 1
        fila = bytearray(crudo[i : i + ancho_fila])
        i += ancho_fila

        if filtro == 1:  # Sub
            for x in range(canales, ancho_fila):
                fila[x] = (fila[x] + fila[x - canales]) & 0xFF
        elif filtro == 2:  # Up
            for x in range(ancho_fila):
                fila[x] = (fila[x] + anterior[x]) & 0xFF
        elif filtro == 3:  # Average
            for x in range(ancho_fila):
                izquierda = fila[x - canales] if x >= canales else 0
                fila[x] = (fila[x] + ((izquierda + anterior[x]) >> 1)) & 0xFF
        elif filtro == 4:  # Paeth
            for x in range(ancho_fila):
                a = fila[x - canales] if x >= canales else 0
                b = anterior[x]
                c = anterior[x - canales] if x >= canales else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                if pa <= pb and pa <= pc:
                    previo = a
                elif pb <= pc:
                    previo = b
                else:
                    previo = c
                fila[x] = (fila[x] + previo) & 0xFF

        filas.append(bytes(fila))
        anterior = fila

    return ancho, alto, filas


# --- Reducción --------------------------------------------------------------


def _pesos(origen: int, destino: int) -> list[list[tuple[int, float]]]:
    """Reparto de cada píxel de destino entre los de origen (media de área)."""
    escala = origen / destino
    tabla: list[list[tuple[int, float]]] = []

    for i in range(destino):
        inicio = i * escala
        fin = inicio + escala
        trozos: list[tuple[int, float]] = []
        posicion = int(inicio)
        while posicion < fin:
            solape = min(fin, posicion + 1) - max(inicio, posicion)
            if solape > 0:
                trozos.append((posicion, solape / escala))
            posicion += 1
        tabla.append(trozos)

    return tabla


def _reducir(
    ancho: int, alto: int, filas: list[bytes], lado: int
) -> list[list[tuple[int, int, int]]]:
    """Reduce la imagen a `lado` x `lado` con media ponderada por área."""
    horizontal = [_pesos(ancho, lado), _pesos(alto, lado)]

    # Primero en horizontal: de (alto x ancho) a (alto x lado).
    intermedio: list[list[list[float]]] = []
    for fila in filas:
        nueva: list[list[float]] = []
        for trozos in horizontal[0]:
            r = g = b = 0.0
            for indice, peso in trozos:
                base = indice * 3
                r += fila[base] * peso
                g += fila[base + 1] * peso
                b += fila[base + 2] * peso
            nueva.append([r, g, b])
        intermedio.append(nueva)

    # Después en vertical.
    salida: list[list[tuple[int, int, int]]] = []
    for trozos_y in horizontal[1]:
        fila: list[tuple[int, int, int]] = []
        for x in range(lado):
            r = g = b = 0.0
            for indice_y, peso in trozos_y:
                pixel = intermedio[indice_y][x]
                r += pixel[0] * peso
                g += pixel[1] * peso
                b += pixel[2] * peso
            fila.append((round(r), round(g), round(b)))
        salida.append(fila)

    return salida


# --- Dibujo de salida -------------------------------------------------------


def _dentro_redondeado(x: float, y: float, lado: float) -> bool:
    """Rectángulo redondeado centrado en 0, con coordenadas -0.5..0.5."""
    media = 0.5
    radio = RADIO
    qx = abs(x) - (media - radio)
    qy = abs(y) - (media - radio)
    distancia = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - radio
    return distancia <= 0.0


def _rgba(pixeles: list[list[tuple[int, int, int]]], redondear: bool) -> bytes:
    lado = len(pixeles)
    paso = 1.0 / (lado * MUESTRAS)
    filas = bytearray()

    for py in range(lado):
        filas.append(0)
        for px in range(lado):
            if not redondear:
                r, g, b = pixeles[py][px]
                filas.extend((r, g, b, 255))
                continue

            dentro = 0
            for sy in range(MUESTRAS):
                for sx in range(MUESTRAS):
                    x = (px * MUESTRAS + sx + 0.5) * paso - 0.5
                    y = (py * MUESTRAS + sy + 0.5) * paso - 0.5
                    if _dentro_redondeado(x, y, lado):
                        dentro += 1

            if dentro == 0:
                filas.extend((0, 0, 0, 0))
                continue

            r, g, b = pixeles[py][px]
            filas.extend((r, g, b, dentro * 255 // (MUESTRAS * MUESTRAS)))

    return bytes(filas)


def _png(lado: int, pixels: bytes) -> bytes:
    def trozo(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    cabecera = struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + trozo(b"IHDR", cabecera)
        + trozo(b"IDAT", zlib.compress(pixels, 9))
        + trozo(b"IEND", b"")
    )


def _ico(png: bytes) -> bytes:
    """Envuelve un PNG cuadrado en un ICO (Windows lo admite desde Vista)."""
    cabecera = struct.pack("<HHH", 0, 1, 1)
    entrada = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 6 + 16)
    return cabecera + entrada + png


def main() -> None:
    if not LOGO.exists():
        raise SystemExit(f"Falta el logo: {LOGO}")

    ancho, alto, filas = _leer_png(LOGO)
    print(f"logo leído: {ancho}x{alto}")

    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    for lado, redondear, nombre in (
        (192, True, "logo-192.png"),
        (512, True, "logo-512.png"),
        (512, False, "logo-maskable-512.png"),
    ):
        reducido = _reducir(ancho, alto, filas, lado)
        destino = ICONS_DIR / nombre
        destino.write_bytes(_png(lado, _rgba(reducido, redondear)))
        print(f"escrito {destino.relative_to(RAIZ)}")

    reducido = _reducir(ancho, alto, filas, 256)
    icono = ICONS_DIR / "bajalo.ico"
    icono.write_bytes(_ico(_png(256, _rgba(reducido, True))))
    print(f"escrito {icono.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
