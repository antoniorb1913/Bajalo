"""Pruebas de humo: el camino que de verdad usa la aplicación.

Las de `test_security.py` comprueban lógica pura. Estas otras arrancan la
aplicación entera (con su middleware y sus cabeceras) y verifican lo que se rompió
de verdad durante el desarrollo:

  - que la página y los archivos se sirvan,
  - que sin la clave la API diga que no y con la clave diga que sí,
  - que las cabeceras de seguridad vayan puestas,
  - que cada navegador reciba su propio identificador de historial.

No hay red ni descargas aquí a propósito: esto tiene que correr en segundos y
siempre. La descarga real la prueba `tools/humo.py` contra un servidor vivo.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app

CLAVE = "clave-solo-para-las-pruebas"

# Un cliente "de casa": el host es local, así que no pasa por la puerta de acceso.
LOCAL = "http://127.0.0.1:8000"
# Un cliente "de fuera": pasa por la puerta y necesita la clave.
FUERA = "https://bajalo.ejemplo.test"


@pytest.fixture()
def datos_temporales(tmp_path, monkeypatch):
    """Aísla el historial y las cookies en una carpeta que se borra sola."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    return tmp_path


@pytest.fixture()
def cliente(datos_temporales) -> TestClient:
    """Cliente local: sin clave, como cuando se usa en el propio PC."""
    return TestClient(app, base_url=LOCAL)


@pytest.fixture()
def cliente_fuera(monkeypatch, datos_temporales) -> TestClient:
    """Cliente de fuera: entra por el dominio público y necesita la clave."""
    monkeypatch.setenv("BAJALO_TOKEN", CLAVE)
    return TestClient(app, base_url=FUERA)


def test_la_pagina_se_sirve(cliente: TestClient) -> None:
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "Bájalo" in respuesta.text


def test_los_archivos_de_la_app_se_sirven(cliente: TestClient) -> None:
    for ruta in ("/app.js", "/styles.css", "/sw.js", "/sin-conexion.html"):
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 200, ruta
        assert respuesta.content, ruta


def test_el_manifest_es_instalable(cliente: TestClient) -> None:
    respuesta = cliente.get("/manifest.webmanifest")
    assert respuesta.status_code == 200

    manifest = json.loads(respuesta.text)
    assert manifest["display"] == "standalone"
    assert len(manifest["icons"]) >= 3
    assert "share_target" in manifest


def test_los_iconos_existen(cliente: TestClient) -> None:
    manifest = json.loads(cliente.get("/manifest.webmanifest").text)
    for icono in manifest["icons"]:
        assert cliente.get(icono["src"]).status_code == 200, icono["src"]


def test_las_cabeceras_de_seguridad_van_puestas(cliente: TestClient) -> None:
    respuesta = cliente.get("/")
    assert "default-src 'self'" in respuesta.headers["content-security-policy"]
    assert respuesta.headers["x-content-type-options"] == "nosniff"
    assert respuesta.headers["x-frame-options"] == "DENY"


def test_cada_navegador_tiene_su_identificador(cliente: TestClient) -> None:
    otro = TestClient(app, base_url=LOCAL)

    cabecera_uno = cliente.get("/api/historial").headers.get("set-cookie", "")
    cabecera_dos = otro.get("/api/historial").headers.get("set-cookie", "")

    assert "bajalo-dispositivo=" in cabecera_uno
    assert "bajalo-dispositivo=" in cabecera_dos
    assert cabecera_uno != cabecera_dos


def test_el_historial_empieza_vacio(cliente: TestClient) -> None:
    datos = cliente.get("/api/historial").json()
    assert datos["ok"] is True
    assert datos["descargas"] == []


# --- La puerta de acceso, desde fuera de casa -------------------------------


def test_sin_clave_la_api_cierra(cliente_fuera: TestClient) -> None:
    assert cliente_fuera.get("/api/salud").status_code == 401


def test_sin_clave_la_pagina_es_publica(cliente_fuera: TestClient) -> None:
    """La página tiene que ser pública: Android la descarga para fabricar la app."""
    assert cliente_fuera.get("/").status_code == 200


def test_el_enlace_de_acceso_deja_pasar(cliente_fuera: TestClient) -> None:
    """El enlace con la clave contesta 303 y guarda la sesión en una cookie."""
    respuesta = cliente_fuera.get(f"/api/salud?t={CLAVE}", follow_redirects=False)

    assert respuesta.status_code == 303
    cookie = respuesta.headers.get("set-cookie", "")
    assert "bajalo=" in cookie
    # La cookie va marcada como Secure: solo viaja por HTTPS, nunca por http.
    assert "Secure" in cookie


def test_con_clave_incorrecta_no_pasa(cliente_fuera: TestClient) -> None:
    assert cliente_fuera.get("/api/salud?t=otra-cosa").status_code == 401


# --- Rotar la clave de acceso -----------------------------------------------


def test_rotar_la_clave(tmp_path, monkeypatch) -> None:
    """`--nueva-clave` cambia la clave y reescribe el enlace, sin tocar los datos reales."""
    from run import nueva_clave

    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "TOKEN_FILE", tmp_path / "token.txt")
    monkeypatch.setattr(config, "ENLACE_FILE", tmp_path / "enlace.txt")

    nueva_clave()
    primera = (tmp_path / "token.txt").read_text(encoding="utf-8").strip()

    assert len(primera) >= 40
    enlace = (tmp_path / "enlace.txt").read_text(encoding="utf-8")
    assert f"?t={primera}" in enlace

    # Una segunda rotación tiene que dar una clave distinta.
    nueva_clave()
    segunda = (tmp_path / "token.txt").read_text(encoding="utf-8").strip()
    assert segunda != primera
