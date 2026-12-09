# Historial — Bájalo

Registro detallado de cada tarea confirmada por el usuario, en orden cronológico.

**Formato obligatorio — cinco campos por entrada:**

1. **Nombre** de la tarea.
2. **¿Qué hace y por qué?** — qué se construyó y qué problema resuelve.
3. **Dónde verlo** — archivo y líneas de código reales.
4. **Cómo comprobar que funciona** — los pasos exactos que se dieron al usuario.
5. **Fecha de creación**.

> Las entradas se añaden **solo** cuando el usuario confirma con "si", "sí" o "todo bien".
> Mientras tanto, la tarea permanece como `esperando validación` en `docs/tareas.md`.

---

<!-- Las entradas se añaden aquí, de la más antigua a la más reciente. -->

## T01 — Esqueleto y arranque

1. **Nombre:** Esqueleto y arranque

2. **¿Qué hace y por qué?:** Monta la base ejecutable del proyecto. Un servidor FastAPI sirve el
   frontend desde el mismo proceso —sin CDN ni dependencias externas, para que la app siga abriendo
   aunque falle internet— y expone `/api/salud`, que informa de la versión del motor y de si `ffmpeg`
   está disponible; está pensado para diagnosticar averías sin abrir una consola. El arranque
   `run.py` espera a que el puerto responda de verdad antes de abrir el navegador y detecta si la app
   ya estaba corriendo, para que un doble clic repetido no muestre un "puerto ocupado" que asusta.
   Incluye los dos scripts de doble clic (`instalar.bat` e `iniciar.bat`) y las dependencias fijadas
   a versiones exactas.

3. **Dónde verlo (archivo y líneas):**
   - `app/config.py` (líneas 14–31): rutas del proyecto y ajustes de servidor.
   - `app/main.py` (líneas 21–43): aplicación FastAPI, `/api/salud` y servido del frontend.
   - `run.py` (líneas 31–86): detección de instancia activa, apertura del navegador y arranque.
   - `iniciar.bat` (líneas 1–20) e `instalar.bat` (líneas 1–41): arranque e instalación por doble clic.
   - `web/index.html` (líneas 1–39) y `web/styles.css` (líneas 1–138): pantalla inicial y estilos base.
   - `requirements.txt` (líneas 1–6) y `requirements-dev.txt` (líneas 1–5): dependencias fijadas.

4. **Cómo comprobar que funciona:** doble clic en `iniciar.bat`; en la ventana de consola aparece
   `Bájalo funcionando en http://127.0.0.1:8000` y el navegador muestra la tarjeta de Bájalo con
   **"Servicio funcionando"** en verde. Abriendo `/api/salud` responde `ok: true`, la versión de
   yt-dlp y `ffmpeg: true`. Un segundo doble clic no da error de puerto ocupado.
   *Limitación conocida:* si el navegador ya estaba abierto, la pestaña se abre pero Windows no le
   permite pasar a primer plano; se resuelve en T13 (acceso directo + arranque invisible).

5. **Fecha de creación:** 2026-12-09

> **PR:** #1 — mergeada en `main` el 2026-12-09 (merge commit `5afbbf1`).

## T02 — Analizar enlace

1. **Nombre:** Analizar enlace

2. **¿Qué hace y por qué?:** Expone `POST /api/info`, que recibe un enlace y devuelve título,
   miniatura, duración, autor, calidades disponibles y si tiene audio, **sin descargar nada**. Es la
   pieza que permite enseñar qué se va a bajar antes de bajar 300 MB. La lógica se separa en tres
   capas para que cada una se pueda cambiar sin tocar las demás: `security.py` valida y normaliza el
   enlace contra una lista blanca de dominios (sin ella el motor haría peticiones a cualquier URL,
   lo que abre la puerta a SSRF), `errors.py` traduce los mensajes en inglés del motor a frases en
   español, y `downloader.py` es la única capa que habla con yt-dlp. Incluye la página
   `/probar.html`, temporal, para que la tarea se pueda comprobar desde el navegador en lugar de
   leyendo JSON; desaparece en T05.

3. **Dónde verlo (archivo y líneas):**
   - `app/security.py` (líneas 32–70): lista blanca de dominios y normalización del enlace.
   - `app/errors.py` (líneas 10–112): jerarquía de errores y tabla de traducción `_HINTS`.
   - `app/downloader.py` (líneas 20–90): opciones del motor, `probe()`, formato de duración y
     resumen, con el filtro que descarta los *storyboards* de YouTube.
   - `app/main.py` (líneas 33–65): modelo de entrada, manejador de errores y endpoint `/api/info`.
   - `web/probar.html` (líneas 1–34) y `web/probar.js` (líneas 1–76): página de pruebas.
   - `web/styles.css` (líneas 103–217): estilos del formulario y del resultado.

4. **Cómo comprobar que funciona:** abrir `http://127.0.0.1:8000/probar.html`, pegar
   `https://www.youtube.com/watch?v=aqz-KE-bpKQ` y pulsar **Analizar**. Aparecen la miniatura, el
   título *"Big Buck Bunny 60fps 4K - Official Blender Foundation Short Film"*, la línea
   *"Blender · 10:35"*, las calidades `2160p, 1440p, 1080p, 720p, 480p, 360p, 240p, 144p`,
   *"Tiene audio"* y *"Plataforma: youtube"*. Con un enlace de otra web (por ejemplo Vimeo) sale en
   rojo *"Solo se pueden descargar enlaces de YouTube, Instagram o Facebook."*

5. **Fecha de creación:** 2026-12-09

> **PR:** pendiente.

## T03 — Descargar vídeo MP4

1. **Nombre:** Descargar vídeo MP4

2. **¿Qué hace y por qué?:** Descarga de verdad, en MP4, con progreso en tiempo real. `jobs.py`
   gestiona cada descarga en un hilo (máximo dos a la vez) y guarda su estado en memoria, que la
   interfaz consulta por HTTP cada 600 ms; no se usa WebSocket a propósito, porque así funciona
   igual detrás de un túnel HTTPS sin configurar nada más. `downloader.download_video()` elige el
   formato, descarga, une vídeo y audio con ffmpeg y devuelve la ruta final.
   Tres decisiones que se tomaron aquí: **H.264 antes que AV1**, porque YouTube sirve AV1 y un móvil
   antiguo puede no reproducirlo; **la calidad va en el nombre del archivo**, porque si no, bajar
   720p después de 144p se saltaba por "ya descargado"; y **la velocidad se formatea en `jobs.py`**,
   porque el texto que da yt-dlp trae códigos de color de consola que se veían como basura en la
   página. Los directos se rechazan antes de empezar con un filtro del motor.

3. **Dónde verlo (archivo y líneas):**
   - `app/jobs.py` (líneas 30–166): estado de cada descarga, hilos, progreso y formateo de velocidad.
   - `app/downloader.py` (líneas 41–122): `_video_format()`, `download_video()` y `_output_path()`.
   - `app/main.py` (líneas 39–102): `DownloadRequest` y las rutas de descarga, estado y entrega.
   - `web/probar.html` (líneas 1–49) y `web/probar.js` (líneas 1–196): barra de progreso y descarga
     automática en móvil.
   - `web/styles.css` (líneas 182–273): barra de progreso y selector de calidad.

4. **Cómo comprobar que funciona:** en `http://127.0.0.1:8000/probar.html`, pegar
   `https://www.youtube.com/watch?v=aqz-KE-bpKQ`, pulsar **Analizar**, elegir **720p** y **Descargar
   vídeo**. La barra avanza y el texto pasa de *"Descargando el vídeo…"* a *"Descargando el audio…"*,
   *"Uniendo vídeo y audio…"* y **"Guardado: ... 720p.mp4"**. El archivo queda en `downloads/` con la
   calidad en el nombre, se ve y suena.

5. **Fecha de creación:** 2026-12-09

> **PR:** pendiente.
