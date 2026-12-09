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

> **PR:** #2 — mergeada en `main` el 2026-12-09 (merge commit `be90cd6`).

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

> **PR:** #3 — mergeada en `main` el 2026-12-09 (merge commit `e9bb011`).

## T04 — Descargar audio MP3

1. **Nombre:** Descargar audio MP3

2. **¿Qué hace y por qué?:** Añade el modo audio: mismo enlace, se pide solo la pista de sonido y
   se convierte a MP3 a 192 kbps con ffmpeg (a 320 apenas se nota en un móvil y ocupa casi el
   doble). La API y el estado del trabajo llevan ahora `mode` (`video` o `audio`), y el jugo común
   de las dos descargas se movió a `_run_download()`: había nueve opciones idénticas duplicadas y
   eso, tarde o temprano, se desincroniza.
   Además se arregló **dónde se guardan los archivos**: se daba por hecho `~/Downloads`, pero en
   este equipo Windows tiene la carpeta Descargas movida a otra unidad y con otro nombre
   (`D:\Users\MSI-PC\Download`, en singular). Ahora se consulta el registro y se usa la carpeta real,
   con `~/Downloads` como reserva.

3. **Dónde verlo (archivo y líneas):**
   - `app/downloader.py` (líneas 24 y 100–180): `AUDIO_BITRATE`, `download_audio()`,
     `_run_download()` compartido y `_output_path()` con extensión de reserva.
   - `app/jobs.py` (líneas 28–173): tipo `Mode`, `Job` con `mode`, `create()` y `_run()` que elige.
   - `app/main.py` (líneas 40–106): `DownloadRequest` con `mode` y `start_download()`.
   - `app/config.py` (líneas 20–78): `_windows_downloads_folder()` y `_default_downloads_dir()`.
   - `web/probar.html` (líneas 1–56) y `web/probar.js` (líneas 1–216): selector Vídeo / Solo audio.
   - `web/styles.css` (líneas 182–303): botones de modo y barra de progreso.

4. **Cómo comprobar que funciona:** en `http://127.0.0.1:8000/probar.html`, pegar
   `https://www.youtube.com/watch?v=aqz-KE-bpKQ`, pulsar **Analizar**, elegir **"Solo audio"** (el
   desplegable de calidad debe desaparecer y el botón cambiar a "Descargar audio") y descargar. Al
   terminar aparece **"Guardado: ... .mp3"** y el archivo está en la carpeta Descargas real de
   Windows, suena y dura 10:35.

5. **Fecha de creación:** 2026-12-09

> **PR:** #4 — mergeada en `main` el 2026-12-09 (merge commit `d1f0d3f`).

## T05 — Pantalla principal

1. **Nombre:** Pantalla principal

2. **¿Qué hace y por qué?:** Sustituye la página de pruebas por la pantalla definitiva, la que usa
   el usuario final. Tres decisiones de diseño mandan aquí:
   **no hay botón "Analizar"**: al dejar de escribir se lee el enlace solo (con 700 ms de espera, para
   no lanzar una petición por cada letra), y un `AbortController` cancela la lectura anterior si el
   usuario sigue escribiendo. **Dos botones grandes y nada más**: "Descargar vídeo" y "Descargar solo
   audio"; la calidad vive en un desplegable discreto con "La mejor" por defecto, de modo que quien no
   la toque ni la vea. **Estado inicial vacío**: solo el campo y una pista; los botones no aparecen
   hasta que hay algo que descargar.
   Se eliminaron `probar.html` y `probar.js`.

3. **Dónde verlo (archivo y líneas):**
   - `web/index.html` (líneas 1–67): estructura de la pantalla.
   - `web/app.js` (líneas 28–249): `analizar()`, `pintar()`, `descargar()` y el seguimiento del
     progreso; el análisis automático está al final del archivo.
   - `web/styles.css` (líneas 1–309): estilos, con la regla `[hidden]` que impide que una clase con
     `display` vuelva a mostrar bloques ocultos.
   - Eliminados: `web/probar.html` y `web/probar.js`.

4. **Cómo comprobar que funciona:** abrir `http://127.0.0.1:8000/`, pegar
   `https://www.youtube.com/watch?v=aqz-KE-bpKQ` sin pulsar nada. Aparecen miniatura, título,
   *"Blender · 10:35"*, el desplegable de calidad y los dos botones. Pulsar "Descargar vídeo" o
   "Descargar solo audio (MP3)": la barra avanza y al final pone **"Guardado: ..."**, con el archivo
   en la carpeta Descargas. Un enlace de otra web (Vimeo) muestra el aviso en rojo debajo del campo.

5. **Fecha de creación:** 2026-12-09

> **PR:** #5 — mergeada en `main` el 2026-12-09 (merge commit `10edb06`).

## T06 — Mis descargas y abrir carpeta

1. **Nombre:** Mis descargas y abrir carpeta

2. **¿Qué hace y por qué?:** Cierra el problema de "he descargado y no encuentro el archivo".
   Tres piezas: un **historial en JSON** (`storage.py`) con las últimas 50 descargas (nombre, tamaño,
   modo, plataforma y fecha) que se escribe al terminar cada trabajo; una **tarjeta "Últimas
   descargas"** bajo la pantalla principal con esos datos y el espacio libre del disco, que avisa si
   quedan menos de 2 GB; y un **botón "Abrir carpeta"** que lanza el Explorador en la carpeta de
   descargas.
   Ese botón es lo único del proyecto que ejecuta un programa, así que lleva doble candado: exige que
   el cliente **y** la URL sean locales. Cuando la app vaya por un túnel, el `Host` deja de ser local
   y la ruta se cierra sola.

3. **Dónde verlo (archivo y líneas):**
   - `app/storage.py` (líneas 24–64): lectura, escritura y recorte del historial.
   - `app/jobs.py` (líneas 32, 70 y 147–187): `platform` en el trabajo y el registro al terminar.
   - `app/main.py` (líneas 113–142): `/api/historial` y `/api/abrir-carpeta` con sus comprobaciones.
   - `web/index.html` (líneas 59–70): la tarjeta del historial.
   - `web/app.js` (líneas 252–328): pintado del historial, espacio libre y apertura de carpeta.
   - `web/styles.css` (líneas 256–383): estilos del historial.

4. **Cómo comprobar que funciona:** descargar cualquier cosa y mirar debajo de la tarjeta: aparece
   **"Últimas descargas"** con el nombre, la fecha, el tamaño y el tipo (*Vídeo* o *Audio*), más una
   línea con el espacio libre. Al pulsar **"Abrir carpeta"** se abre el Explorador de Windows en
   `D:\Users\MSI-PC\Download`. Llamando a `/api/abrir-carpeta` con un `Host` ajeno responde
   *"Esa opción solo funciona desde el propio ordenador."*

5. **Fecha de creación:** 2026-12-09

> **PR:** #6 — mergeada en `main` el 2026-12-09 (merge commit `ffc24eb`).

## T07 — PWA instalable

1. **Nombre:** PWA instalable

2. **¿Qué hace y por qué?:** Convierte la web en una aplicación que se instala en la pantalla de
   inicio, sin pasar por ninguna tienda. Tres piezas: el **manifest** (nombre, colores, `standalone`
   e iconos, incluido uno *maskable* para que Android no recorte el dibujo), un **service worker** y
   los **iconos PNG**.
   El service worker usa **red primero y caché solo si falla**. Con caché primero, una actualización
   se quedaría pegada en el móvil durante días, y depurar eso es un infierno. Aquí el objetivo no es
   funcionar sin internet (sin servidor no hay nada que descargar), sino que Chrome considere la app
   instalable y arranque al instante.
   Los iconos se generan con `tools/make_icons.py`, que dibuja y codifica el PNG **sin dependencias
   externas**: añadir Pillow solo para tres imágenes no se justificaba.

3. **Dónde verlo (archivo y líneas):**
   - `web/manifest.webmanifest` (líneas 1–33): identidad, colores y los tres iconos.
   - `web/sw.js` (líneas 17–54): instalación, activación y estrategia de red.
   - `tools/make_icons.py` (líneas 1–141): generación de los PNG sin dependencias.
   - `web/index.html` (líneas 9–11): referencia al manifest y a los iconos.
   - `web/app.js` (líneas 330–338): registro del service worker.

4. **Cómo comprobar que funciona:** abrir `http://127.0.0.1:8000/` y usar el icono de instalar de la
   barra de direcciones (o menú ⋮ → "Instalar Bájalo"). Se abre en **una ventana propia, sin barra de
   direcciones**, con el icono azul, y queda instalada (la barra muestra "Desinstalar"). En
   **F12 → Application** aparecen el manifest y el service worker activos.

5. **Fecha de creación:** 2026-12-09

> **PR:** #7 — mergeada en `main` el 2026-12-09 (merge commit `123cc0d`).

## T08 — Acceso desde fuera de casa

1. **Nombre:** Acceso desde fuera de casa

2. **¿Qué hace y por qué?:** Abre la app a internet sin dejarla abierta a cualquiera. La URL pública
   la sirve **Tailscale Funnel** (`desktop-s22k5u6.tail6275cd.ts.net` → `127.0.0.1:8000`), y delante
   hay una **puerta con clave**.
   Tres decisiones sostienen esto:
   **`Host` y no IP para saber si vienes de fuera**: con un túnel de por medio, el cliente siempre
   parece local porque el túnel conecta desde `127.0.0.1`; el `Host` sí conserva el dominio público.
   **La clave se cambia por una cookie y se limpia de la URL**: si se queda en la barra de
   direcciones, acaba en el historial y en cualquier captura de pantalla.
   **El archivo se borra del PC al entregarlo**: se usa una tarea de fondo que solo corre si la
   respuesta se envió entera; si el móvil corta a medias, el archivo se queda para reintentar.
   Se añadió `docs/acceso-remoto.md` con la guía completa.

3. **Dónde verlo (archivo y líneas):**
   - `app/security.py` (líneas 42 y 89–153): `LOCAL_HOSTS`, detección de petición local, la clave y
     la pantalla de acceso.
   - `app/main.py` (líneas 28, 46–82 y 135–150): la puerta, la cookie y el borrado tras la entrega.
   - `app/config.py` (línea 18): ruta de `data/token.txt`.
   - `docs/acceso-remoto.md` (líneas 1–65): guía de uso, comandos y resolución de problemas.
   - `AGENTS.md` (apartado 10, decisiones 10 y 11): la regla queda escrita.

4. **Cómo comprobar que funciona:** entrar en `https://desktop-s22k5u6.tail6275cd.ts.net` desde el
   móvil **con datos móviles**: sin la clave sale la pantalla "Acceso privado" (401); con el enlace
   de `data/enlace.txt` entra directo y la guarda un año. Desde ahí se puede descargar, el archivo
   llega a la carpeta Descargas del teléfono y **desaparece del PC**. En el propio PC la app no pide
   nada.

5. **Fecha de creación:** 2026-12-09

> **PR:** #8 — mergeada en `main` el 2026-12-09 (merge commit `8f40f80`).

## T13 — Arranque invisible y acceso directo

1. **Nombre:** Arranque invisible y acceso directo

2. **¿Qué hace y por qué?:** Hace que la app esté siempre lista sin que nadie abra una consola.
   Tres piezas: los dos accesos directos (`Bájalo` en el escritorio, que arranca el servidor si hace
   falta y abre la app; `Bájalo (servidor)` en el Autoarranque de Windows, con `--no-browser` para no
   abrir pestañas en cada inicio de sesión), el **icono `.ico`** generado por el mismo script que los
   PNG, y el arreglo de un fallo que apareció al probarlo: **con `pythonw` no hay consola, así que
   `sys.stdout` y `sys.stderr` son `None` y el servidor moría nada más arrancar**. Ahora la salida va
   a `data/servidor.log`, que además sirve para diagnosticar.

3. **Dónde verlo (archivo y líneas):**
   - `run.py` (líneas 61–117): `_preparar_salida()`, `--no-browser` y el arranque.
   - `tools/make_icons.py` (líneas 132–163): generación del `.ico` sin dependencias.
   - Los accesos directos no viven en el repositorio: son de Windows
     (`%USERPROFILE%\Desktop` y `%APPDATA%\...\Startup`).

4. **Cómo comprobar que funciona:** doble clic en **"Bájalo"** del escritorio: se abre el navegador
   con la app y **no aparece ninguna ventana negra**. Después, reiniciar el PC: tras iniciar sesión,
   sin tocar nada, el enlace del móvil sigue funcionando porque el servidor ha arrancado solo.

5. **Fecha de creación:** 2026-12-09

> **PR:** #9 — mergeada en `main` el 2026-12-09 (merge commit `1eb3893`).

## T14 — Instalable en Android

1. **Nombre:** Instalable en Android

2. **¿Qué hace y por qué?:** Chrome solo considera instalable una web si puede leer el manifest y
   registrar el service worker. Con la puerta de la clave, esas peticiones también pedían la clave y,
   cuando una fallaba, el service worker no se instalaba y Chrome dejaba de ofrecer "Instalar",
   quedándose solo el acceso directo.
   Se separaron las aguas: **manifest, service worker, CSS, JS de interfaz e iconos se sirven sin
   clave** (no hay nada sensible ahí) y todo lo demás (`/` y `/api/*`) sigue protegido. Además se
   cambió `cache.addAll` por `allSettled` en `sw.js`, para que una descarga fallida no tumbe la
   instalación del service worker.

3. **Dónde verlo (archivo y líneas):**
   - `app/security.py` (líneas 104–117): `is_public_path()` con la lista blanca.
   - `app/main.py` (líneas 46–82): la puerta consulta esa lista.
   - `web/sw.js` (líneas 17–31): instalación tolerante a fallos.

4. **Cómo comprobar que funciona:** en Chrome del móvil, abrir el enlace y usar **⋮ → "Instalar
   aplicación"**. Debe ofrecer instalar (no solo acceso directo) y, al aceptar, abrirse en ventana
   propia con el icono de la flecha. Si antes se había intentado, hay que borrar los datos del sitio
   para que Chrome olvide el service worker fallido.

5. **Fecha de creación:** 2026-12-09

> **PR:** #9 — mergeada en `main` el 2026-12-09 (merge commit `1eb3893`).

## T10 — Errores en español y actualización del motor

1. **Nombre:** Errores en español y actualización del motor

2. **¿Qué hace y por qué?:** Añade un botón discreto en el pie ("Motor 2026.12.06") que actualiza
   yt-dlp desde la propia app, sin abrir una consola. yt-dlp se queda viejo cada vez que YouTube
   cambia algo y entonces **todas** las descargas fallan a la vez; con esto se arregla sin depender
   de que alguien esté delante del PC.
   Decisión importante: **la versión nueva no entra en vigor hasta reiniciar la app** (Python ya
   tiene el módulo en memoria) y el mensaje lo dice tal cual. Se descartó reiniciar el proceso por
   cuenta propia: un reinicio automático mal hecho dejaría al usuario sin app y sin forma de
   arreglarlo.

3. **Dónde verlo (archivo y líneas):**
   - `app/engine.py` (líneas 26–66): versión instalada y ejecución de `pip`.
   - `app/main.py` (líneas 174–196): `/api/motor` y `/api/motor/actualizar`.
   - `web/app.js` (líneas 344–392): el botón y sus mensajes.
   - `web/index.html` (línea 79): el botón del pie.

4. **Cómo comprobar que funciona:** en el pie pone **"Motor 2026.12.06"**. Al pulsarlo aparece
   *"Actualizando…"* unos segundos y luego, encima del campo, *"El motor ya estaba al día
   (2026.12.6)."* Si hubiera versión nueva, diría que hay que reiniciar para aplicarla.

5. **Fecha de creación:** 2026-12-09

> **PR:** #10 — mergeada en `main` el 2026-12-09 (merge commit `a926802`).

## T15 — Vaciar el historial

1. **Nombre:** Vaciar el historial

2. **¿Qué hace y por qué?:** Añade un botón **"Limpiar"** en la cabecera de "Últimas descargas", con
   `DELETE /api/historial` y `storage.clear()`. **No borra ningún archivo**, solo la lista, y por eso
   pide confirmación con ese aviso escrito: un botón que dice "historial" y borra sin preguntar puede
   hacer pensar que se llevan por delante los vídeos.

3. **Dónde verlo (archivo y líneas):**
   - `app/storage.py` (líneas 67–71): `clear()`.
   - `app/main.py` (líneas 167–170): la ruta `DELETE`.
   - `web/index.html` (línea 67) y `web/app.js` (líneas 393–411): el botón y la confirmación.
   - `web/styles.css` (líneas 290–295): la fila de acciones de la cabecera.

4. **Cómo comprobar que funciona:** pulsar **"Limpiar"** → diálogo de confirmación → aceptar → la
   tarjeta desaparece. Los archivos siguen en la carpeta de Descargas.

5. **Fecha de creación:** 2026-12-09

> **PR:** #10 — mergeada en `main` el 2026-12-09 (merge commit `a926802`).

## T16 — Aviso de descarga finalizada

1. **Nombre:** Aviso de descarga finalizada

2. **¿Qué hace y por qué?:** Cuando una descarga termina, el texto de estado se convierte en un
   **aviso verde con "✓ Descarga finalizada"** y el nombre del archivo debajo. En el móvil añade una
   tercera línea: *"Guardado en tu teléfono"*.
   Se hizo reutilizando el párrafo de estado en vez de añadir otro bloque: menos cachivaches en
   pantalla y el mismo sitio donde el usuario ya estaba mirando el porcentaje.

3. **Dónde verlo (archivo y líneas):**
   - `web/app.js` (líneas 127–165): `pintarProgreso()`, con el aviso en la rama de terminado.
   - `web/styles.css` (líneas 257–268): el estilo verde del aviso.

4. **Cómo comprobar que funciona:** descargar algo y, al terminar, ver la caja verde con
   **"✓ Descarga finalizada"** y el nombre del archivo. Desaparece al empezar otra descarga o al
   borrar el enlace del campo.

5. **Fecha de creación:** 2026-12-09

> **PR:** #10 — mergeada en `main` el 2026-12-09 (merge commit `a926802`).

## T09 — Cookies: Instagram y YouTube

1. **Nombre:** Cookies: Instagram y YouTube

2. **¿Qué hace y por qué?:** Permite cargar un `cookies.txt` exportado del navegador para que el
   motor descargue contenido que exige sesión iniciada (la mayoría de Instagram, y algunos vídeos de
   YouTube). No se guardan credenciales: se guarda la llave de una sesión que ya existe en el
   navegador, y la app nunca inicia sesión por su cuenta.
   El archivo se valida (formato Netscape, tope de 5 MB), se guarda en `data/cookies.txt` con permisos
   de solo el dueño y **no se sirve nunca por HTTP**. La subida va en una página aparte, `/ajustes`,
   cuyo enlace solo aparece cuando se entra desde el propio PC.
   **Decisión de uso:** queda vacío por defecto. Los reels públicos ya funcionan sin cookies, así que
   activarlo es una decisión puntual para cuando Instagram cierre la puerta, no una mejora general.

3. **Dónde verlo (archivo y líneas):**
   - `app/cookies.py` (líneas 24–65): estado, guardado validado y borrado.
   - `app/main.py` (líneas 174–197): `/api/cookies` (GET, POST y DELETE).
   - `web/ajustes.html` (líneas 1–41) y `web/ajustes.js` (líneas 1–88): la página de ajustes.
   - `docs/cookies.md` (líneas 1–46): cómo exportarlas y qué esperar.

4. **Cómo comprobar que funciona:** abrir `/ajustes.html` desde el PC, elegir un `cookies.txt` y
   subirlo: debe responder *"Cookies cargadas (X KB), del ... "*. Un archivo que no sea un
   `cookies.txt` se rechaza con *"Ese archivo no parece un cookies.txt"*. El botón "Borrar cookies"
   deja el estado en *"No hay cookies cargadas"*.
   *(La prueba con un enlace real de Instagram queda pendiente: se decidió no activarlas hasta que
   haga falta.)*

5. **Fecha de creación:** 2026-12-09

> **PR:** pendiente.

## T11 — Seguridad y límites

1. **Nombre:** Seguridad y límites

2. **¿Qué hace y por qué?:** Cierra lo que quedaba abierto de la exposición a internet.
   **Cabeceras de seguridad** en todas las respuestas (CSP, `nosniff`, `DENY`, `Referrer-Policy`). La
   CSP deja pasar solo los archivos propios y las miniaturas de los vídeos: nada de scripts de fuera.
   **Límite de intentos fallidos** con la clave: 10 por cuarto de hora y por IP real, después 429.
   **29 pruebas automáticas** de la validación de enlaces, la lista blanca de archivos públicos y el
   propio límite.
   Fallo encontrado al probarlo: detrás del túnel **todos los clientes parecen `127.0.0.1`**, así que
   un límite "por IP" a secas habría permitido que un desconocido bloqueara la app para todos. Se
   arregló leyendo `X-Forwarded-For`, que es donde Tailscale pone la IP real.

3. **Dónde verlo (archivo y líneas):**
   - `app/limits.py` (líneas 1–48): ventana de fallos por IP.
   - `app/main.py` (líneas 46–120): la puerta con el límite y las cabeceras de seguridad.
   - `tests/test_security.py` (líneas 1–99): las 29 pruebas.

4. **Cómo comprobar que funciona:** la app se usa igual que antes (miniatura, descarga, aviso de fin).
   En **F12 → Network → la petición de `/`** aparecen las cabeceras. Probando con IPs falsas en
   `X-Forwarded-For`: a partir del intento 11 responde 429, y otra IP distinta sigue recibiendo 401.

5. **Fecha de creación:** 2026-12-09

> **PR:** pendiente.

## T12 — README, documentación y pulido

1. **Nombre:** README, documentación y pulido

2. **¿Qué hace y por qué?:** Escribe el `README.md` con lo que se espera de un README y no siempre
   tiene: qué es, cómo se usa (para quien lo usa), requisitos e instalación (para quien lo monta),
   dónde acaban los archivos, mantenimiento, estructura, cómo pasar las pruebas y aviso legal.
   Además se actualizó la estructura del `AGENTS.md`, que seguía mostrando el proyecto de la tarea 3
   y no mencionaba `tools/`, `ajustes.*` ni las guías de `docs/`. Y se hizo la revisión final: `ruff`
   limpio, 29 pruebas en verde y los tres archivos JS con sintaxis válida.

3. **Dónde verlo (archivo y líneas):**
   - `README.md` (líneas 1–114): la puerta de entrada al proyecto.
   - `AGENTS.md` (apartado 3): estructura real del proyecto.
   - `docs/acceso-remoto.md` y `docs/cookies.md`: las dos guías que enlaza el README.

4. **Cómo comprobar que funciona:** abrir `README.md` y leerlo de arriba abajo. Al terminarlo hay que
   saber qué hace la app, cómo arrancarla y qué hacer si deja de descargar, sin haber mirado código.

5. **Fecha de creación:** 2026-12-09

> **PR:** pendiente.
