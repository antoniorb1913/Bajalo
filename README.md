# Bájalo

Descarga **vídeo (MP4)** y **audio (MP3)** de **YouTube, Instagram y Facebook** pegando un enlace.

Está pensada para que la use gente que no es técnica: un campo, dos botones y ya. Funciona en el PC y
en el móvil, y se instala como una app normal (sin pasar por ninguna tienda).

---

## Cómo se usa

1. Abre **Bájalo**.
2. Pega el enlace del vídeo en el campo. No hay que pulsar nada más: la app lo lee sola y enseña la
   miniatura, el título y la duración.
3. Pulsa **"Descargar vídeo"** o **"Descargar solo audio (MP3)"**.
4. Espera la barra. Al terminar sale **"✓ Descarga finalizada"** con el nombre del archivo.

Los archivos aparecen en la **carpeta Descargas** del ordenador. En el móvil, en la carpeta Descargas
del teléfono.

Si algo falla, sale un mensaje en rojo debajo del campo explicando qué ha pasado.

---

## Para quien lo instala

### Requisitos

- Windows 10 u 11.
- **Python 3.12** (marcando "Add python.exe to PATH" al instalar).
- **ffmpeg** disponible en el PATH.
- Conexión a internet.

### Primera vez

1. Doble clic en **`instalar.bat`**. Crea el entorno y descarga las dependencias.
2. Doble clic en **`iniciar.bat`**. Se abre el navegador con la app.

### Uso diario

- **`iniciar.bat`** arranca el servidor y abre la app.
- Para que arranque solo al encender el PC, crea un acceso directo a
  `.venv\Scripts\pythonw.exe` con el argumento `run.py --no-browser` en la carpeta
  **Inicio** de Windows (`shell:startup`). Así no aparece ninguna ventana de consola.
- El registro del servidor, cuando arranca sin consola, está en `data\servidor.log`.

### Acceso desde fuera de casa

Para usarla desde otra casa o con datos móviles hace falta una URL pública con HTTPS y una clave de
acceso. Está explicado paso a paso en **[`docs/acceso-remoto.md`](docs/acceso-remoto.md)**.

---

## Dónde van las descargas

En la **carpeta Descargas real de Windows**, la que abre el Explorador. No se puede suponer
`C:\Users\<usuario>\Downloads`: esa carpeta puede existir y estar redirigida a otra unidad, así que
la app le pregunta a Windows dónde está (registro, `User Shell Folders`).

---

## Mantenimiento

| Cuándo | Qué |
|---|---|
| La app deja de descargar de golpe | Pulsa **"Motor …"** en el pie. Actualiza yt-dlp, el programa que entiende las webs. Después, reinicia la app |
| Instagram pide iniciar sesión | Exporta las cookies del navegador y súbelas en **Ajustes**. Ver [`docs/cookies.md`](docs/cookies.md) |
| Quieres vaciar la lista de últimas descargas | Botón **"Limpiar"**. No borra los archivos |
| Algo falla y no sabes qué | Mira `data\servidor.log`: cada línea lleva fecha, nivel y qué pasó |
| Si tres descargas seguidas fallan | La app te lo dice en el propio mensaje: pulsa **"Actualizar"** |
| Quieres una copia de seguridad | `python tools\copia.py`: guarda `data\` comprimido en `copias\` |
| El enlace de acceso se ha compartido de más | `python run.py --nueva-clave`: clave nueva y enlace nuevo; los demás dejan de entrar |

---

## Estructura del proyecto

```
app/          backend (FastAPI): rutas, motor de descarga, trabajos, seguridad
web/          frontend: HTML, CSS, JS, manifest y service worker de la PWA
docs/         tareas, historial, guías de acceso remoto y cookies
tests/        pruebas automáticas
tools/        generación de iconos
downloads/    almacén temporal de reserva (los archivos van a Descargas)
data/         historial, clave de acceso y cookies (fuera de git)
```

---

## Desarrollo

```bash
# entorno
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# pruebas
.venv\Scripts\python.exe -m pytest

# comprobación de punta a punta, con el servidor en marcha
.venv\Scripts\python.exe tools\humo.py --descarga

# formato y lint
.venv\Scripts\python.exe -m ruff format .
.venv\Scripts\python.exe -m ruff check .

# iconos de la app (a partir de tools\logo.png)
.venv\Scripts\python.exe tools\make_icons.py
```

Las reglas del proyecto (stack, arquitectura, flujo de trabajo) están en
[`AGENTS.md`](AGENTS.md). Las tareas y lo ya hecho, en [`docs/tareas.md`](docs/tareas.md) y
[`docs/HISTORIAL.md`](docs/HISTORIAL.md).

---

## Aviso

Herramienta para **uso personal y privado**. Descargar contenido de terceros puede ir contra los
términos de las plataformas y contra los derechos de autor; úsala solo con contenido que tengas
derecho a descargar. No se incluye ningún sistema para saltar protecciones de pago (DRM).
