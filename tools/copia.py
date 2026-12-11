"""Copia de seguridad de lo que no se puede recuperar.

`data/` guarda tres cosas que no están en git y que costaría reconstruir:

  - la clave de acceso (`token.txt` y `enlace.txt`): sin ella hay que volver a
    abrir el enlace en cada dispositivo;
  - las cookies de Instagram;
  - el historial de descargas.

Este script lo comprime todo en `copias/` con la fecha en el nombre y va borrando
las copias antiguas, para que no se acumulen sin control.

Uso:

    python tools/copia.py
    python tools/copia.py --conservar 5
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
COPIAS = RAIZ / "copias"

CONSERVAR_POR_DEFECTO = 10


def copiar(conservar: int) -> Path:
    if not DATOS.exists():
        raise SystemExit("No hay carpeta data/: no hay nada que copiar.")

    COPIAS.mkdir(parents=True, exist_ok=True)
    nombre = f"bajalo-{datetime.now().strftime('%Y%m%d-%H%M')}.zip"
    destino = COPIAS / nombre

    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as archivo:
        for ruta in sorted(DATOS.rglob("*")):
            # El registro puede ser grande y no hace falta para reconstruir nada.
            if ruta.is_file() and ruta.suffix != ".log":
                archivo.write(ruta, ruta.relative_to(DATOS))

    antiguas = sorted(COPIAS.glob("bajalo-*.zip"))[:-conservar]
    for vieja in antiguas:
        vieja.unlink()

    return destino


def main() -> int:
    parser = argparse.ArgumentParser(description="Copia de seguridad de data/.")
    parser.add_argument(
        "--conservar",
        type=int,
        default=CONSERVAR_POR_DEFECTO,
        help="cuántas copias guardar (por defecto 10)",
    )
    args = parser.parse_args()

    destino = copiar(max(1, args.conservar))
    print(f"Copia guardada: {destino.relative_to(RAIZ)}")
    print(f"  {destino.stat().st_size // 1024} KB")
    print("  Guárdala fuera de este PC si quieres estar a salvo de un disco roto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
