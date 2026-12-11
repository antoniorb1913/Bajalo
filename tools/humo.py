"""Comprueba la aplicación de punta a punta contra un servidor vivo.

Las pruebas de `tests/` no tocan la red. Este script sí: abre la app de verdad,
pregunta a la API y, si se le pide, lanza una descarga y espera a que termine.
Sirve para dos momentos:

  - después de cada cambio, antes de decir "ya está";
  - después de instalar en otro equipo, para saber que todo responde.

Uso:

    python tools/humo.py
    python tools/humo.py --url https://mi-dominio --clave XXXX
    python tools/humo.py --descarga

Sale con código 1 si algo falla, así que se puede usar en un script o en un CI.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx

# El script vive en `tools/`; para poder importar el paquete `app` hay que añadir
# la raíz del proyecto al camino de búsqueda.
RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app import config

# Un vídeo corto y estable, a la calidad más baja: solo se comprueba que el
# circuito completo funciona, no la calidad de la descarga.
VIDEO_DE_PRUEBA = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
ESPERA_MAXIMA_DESCARGA = 180


def _marca(ok: bool) -> str:
    return "OK  " if ok else "FALLO"


class Comprobador:
    def __init__(self, base: str, clave: str | None) -> None:
        self.base = base.rstrip("/")
        self.clave = clave
        self.fallos = 0
        # Solo se borra el archivo de prueba si el servidor está en este PC: en
        # uno remoto no sabemos dónde ha caído y no se toca nada a ciegas.
        self.local = urlsplit(self.base).hostname in {"127.0.0.1", "localhost"}
        self.cliente = httpx.Client(timeout=30, follow_redirects=True)

        if clave:
            # El enlace con la clave deja la sesión guardada en una cookie.
            self.cliente.get(f"{self.base}/?t={clave}")

    def comprobar(self, nombre: str, ok: bool, detalle: str = "") -> None:
        if not ok:
            self.fallos += 1
        print(f"  [{_marca(ok)}] {nombre}{f': {detalle}' if detalle else ''}")

    def ejecutar(self, descarga: bool) -> int:
        print(f"Comprobando {self.base}\n")

        respuesta = self.cliente.get(f"{self.base}/")
        self.comprobar(
            "la página carga",
            respuesta.status_code == 200 and "Bájalo" in respuesta.text,
            f"HTTP {respuesta.status_code}",
        )

        cabeceras = respuesta.headers
        self.comprobar(
            "cabeceras de seguridad",
            "content-security-policy" in cabeceras
            and cabeceras.get("x-frame-options") == "DENY",
        )

        manifest = self.cliente.get(f"{self.base}/manifest.webmanifest")
        iconos = manifest.json().get("icons", []) if manifest.status_code == 200 else []
        self.comprobar("el manifest existe", manifest.status_code == 200)
        self.comprobar("trae iconos", len(iconos) >= 3, f"{len(iconos)} iconos")

        if iconos:
            rotos = [
                icono["src"]
                for icono in iconos
                if self.cliente.get(f"{self.base}{icono['src']}").status_code != 200
            ]
            self.comprobar("los iconos responden", not rotos, ", ".join(rotos))

        if self.clave:
            self.comprobar(
                "sin clave, la API cierra",
                httpx.get(f"{self.base}/api/salud", timeout=30).status_code == 401,
            )

        salud = self.cliente.get(f"{self.base}/api/salud")
        self.comprobar(
            "la API responde",
            salud.status_code == 200,
            f"HTTP {salud.status_code}",
        )

        if salud.status_code == 200:
            datos = salud.json()
            self.comprobar(
                "yt-dlp disponible", bool(datos.get("yt_dlp")), str(datos.get("yt_dlp"))
            )
            self.comprobar("ffmpeg disponible", bool(datos.get("ffmpeg")))

        if descarga and salud.status_code == 200:
            self._descarga()

        print()
        if self.fallos:
            print(f"RESULTADO: {self.fallos} comprobación(es) fallida(s)")
            return 1
        print("RESULTADO: todo correcto")
        return 0

    def _descarga(self) -> None:
        print("\n  Descargando un vídeo corto de prueba (puede tardar un minuto)…")

        inicio = time.monotonic()
        pedir = self.cliente.post(
            f"{self.base}/api/download",
            json={"url": VIDEO_DE_PRUEBA, "mode": "video", "quality": 144},
        )
        if pedir.status_code != 200:
            self.comprobar("la descarga arranca", False, f"HTTP {pedir.status_code}")
            return

        trabajo = pedir.json()["job_id"]
        estado = {}
        for _ in range(ESPERA_MAXIMA_DESCARGA):
            time.sleep(1)
            estado = self.cliente.get(f"{self.base}/api/jobs/{trabajo}").json()
            if estado.get("finished"):
                break

        bien = estado.get("status") == "done"
        self.comprobar(
            "la descarga termina",
            bien,
            estado.get("error")
            or f"{estado.get('status')} en {time.monotonic() - inicio:.0f} s",
        )

        if bien and estado.get("filename"):
            self._borrar_resto(estado["filename"])

    def _borrar_resto(self, nombre: str) -> None:
        """Borra el archivo de prueba del disco, para no dejar basura."""
        if not self.local:
            return

        ruta = Path(config.DOWNLOADS_DIR) / nombre
        if ruta.exists():
            ruta.unlink()
            print(f"  (borrado el archivo de prueba: {nombre})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Comprueba Bájalo de punta a punta.")
    parser.add_argument(
        "--url", default="http://127.0.0.1:8000", help="dirección del servidor"
    )
    parser.add_argument(
        "--clave", default=None, help="clave de acceso, si el servidor la pide"
    )
    parser.add_argument(
        "--descarga",
        action="store_true",
        help="lanza una descarga real de prueba (más lento)",
    )
    args = parser.parse_args()

    comprobador = Comprobador(args.url, args.clave)
    return comprobador.ejecutar(args.descarga)


if __name__ == "__main__":
    sys.exit(main())
