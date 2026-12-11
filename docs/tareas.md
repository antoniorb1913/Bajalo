# Tareas — Bájalo

> Este archivo es la única fuente de verdad del estado del proyecto.
> **Estados:** `pendiente` · `en curso` · `esperando validación` · `✅ confirmada` · `❌ bloqueada`
>
> **Regla:** una tarea = una rama = una PR. **Ninguna tarea se marca `✅` sin que el usuario lo haya
> confirmado explícitamente** con "si", "sí" o "todo bien".

## Resumen

| ID | Tarea | Estado | Rama |
|---|---|---|---|
| T01 | Esqueleto y arranque | ✅ confirmada | `feat/T01-esqueleto` |
| T02 | Analizar enlace | ✅ confirmada | `feat/T02-analizar-enlace` |
| T03 | Descargar vídeo MP4 | ✅ confirmada | `feat/T03-descargar-video` |
| T04 | Descargar audio MP3 | ✅ confirmada | `feat/T04-descargar-audio` |
| T05 | Pantalla principal | ✅ confirmada | `feat/T05-pantalla-principal` |
| T06 | Mis descargas y abrir carpeta | ✅ confirmada | `feat/T06-mis-descargas` |
| T07 | PWA instalable | ✅ confirmada | `feat/T07-pwa` |
| T08 | Acceso desde fuera de casa | ✅ confirmada | `feat/T08-acceso-remoto` |
| T09 | Cookies: Instagram y YouTube | ✅ confirmada | `feat/T09-cookies` |
| T10 | Errores en español y actualización del motor | ✅ confirmada | `feat/T10-robustez` |
| T11 | Seguridad y límites | ✅ confirmada | `feat/T11-seguridad` |
| T12 | README, documentación y pulido | ✅ confirmada | `docs/T12-readme` |
| T17 | Historial separado por dispositivo | ✅ confirmada | `feat/T17-historial-dispositivo` |
| T18 | Compartir desde otra app (Android) | ❌ bloqueada | `feat/T18-compartir` |
| T19 | Botón "Pegar enlace copiado" | ✅ confirmada | `feat/T19-pegar` |
| T20 | Arreglos: caché, acceso y miniaturas | ✅ confirmada | `feat/T20-arreglos` |
| T21 | Modo oscuro y retoques de interfaz | ✅ confirmada | `feat/T21-modo-oscuro` |
| T22 | Aviso de "PC apagado" | ✅ confirmada | `feat/T22-sin-conexion` |
| T23 | Logo propio de la app | ✅ confirmada | `feat/T23-logo` |
| T24 | Pruebas de humo y comprobación de punta a punta | ✅ confirmada | `feat/T24-humo` |
| T25 | Registro con fecha, niveles y rotación | ✅ confirmada | `feat/T25-registro` |
| T26 | Limpieza de restos y noindex | ✅ confirmada | `feat/T26-limpieza` |
| T27 | Comprobaciones automáticas (CI) | ✅ confirmada | `feat/T27-ci` |
| T28 | Versionado por huella y service worker mínimo | ✅ confirmada | `feat/T28-versiones` |
| T29 | Interfaz en módulos | ✅ confirmada | `feat/T29-modulos` |
| T30 | La marca en la cabecera y menos ruido | ✅ confirmada | `feat/T30-diseno` |
| T31 | Rotar la clave, HSTS, aviso del motor y copia de seguridad | ✅ confirmada | `feat/T31-obligatorias` |
| T32 | La cabecera vuelve a la flecha | ✅ confirmada | `feat/T32-cabecera` |
| T13 | Arranque invisible y acceso directo | ✅ confirmada | `feat/T13-acceso-directo` |
| T14 | Instalable en Android | ✅ confirmada | `feat/T14-android` |
| T15 | Vaciar el historial | ✅ confirmada | `feat/T15-limpiar-historial` |
| T16 | Aviso de descarga finalizada | ✅ confirmada | `feat/T16-aviso-fin` |

---

## Detalle de cada tarea

### T01 — Esqueleto y arranque

**Qué se hace:** estructura de carpetas, `requirements.txt`, `.gitignore`, servidor FastAPI mínimo
sirviendo la página inicial, endpoint `/salud` y `iniciar.bat` que arranca todo con doble clic.

**Criterio de aceptación:** doble clic en `iniciar.bat` → se abre el navegador solo → se ve la
pantalla de Bájalo con el texto "Servicio funcionando".

---

### T02 — Analizar enlace

**Qué se hace:** al pegar una URL, el servidor la resuelve con `yt-dlp` sin descargar nada y
devuelve título, miniatura, duración y las calidades disponibles. Lista blanca de dominios
(YouTube, Instagram, Facebook).

**Criterio de aceptación:** pegas un enlace de YouTube → aparecen el título, la miniatura y la
duración correctos, sin haber descargado nada.

---

### T03 — Descargar vídeo MP4

**Qué se hace:** descarga en MP4 con la calidad elegida, uniendo vídeo y audio con ffmpeg. Progreso
en tiempo real (porcentaje, velocidad, tiempo restante). Archivo en `downloads/`.

**Criterio de aceptación:** pegas un enlace → eliges "Vídeo" → se ve la barra avanzando → al
terminar, el archivo existe en la carpeta `downloads` y se reproduce correctamente.

---

### T04 — Descargar audio MP3

**Qué se hace:** extrae solo el audio y lo convierte a MP3 con ffmpeg. Progreso en tiempo real.

**Criterio de aceptación:** mismo enlace → eliges "Solo audio" → aparece un `.mp3` que se escucha
bien en cualquier reproductor.

---

### T05 — Pantalla principal

**Qué se hace:** la interfaz definitiva: campo grande para pegar, detección automática de la
plataforma, botón de Vídeo / Solo audio, selector de calidad plegado, botón de descargar grande.
Diseño responsive para PC y móvil, letra grande y alto contraste.

**Criterio de aceptación:** se puede descargar un vídeo y un audio sin tocar nada más, y en el móvil
se ve cómodo de usar con el dedo.

---

### T06 — Mis descargas y abrir carpeta

**Qué se hace:** pantalla con las descargas hechas (nombre, tamaño, fecha), botón para volver a
descargar el archivo al dispositivo, borrar, y "Abrir carpeta" en el PC. Aviso si queda poco espacio.

**Ciclo de vida del archivo (decisión cerrada):** si la descarga se pidió desde el PC, el archivo se
queda en `downloads/`. Si se pidió desde el móvil, se borra del PC **en cuanto el móvil lo ha
recibido entero**, para no ocupar espacio. Si la entrega falla a medias, **no se borra**: se queda
para poder reintentar sin volver a bajarlo de YouTube.

**Criterio de aceptación:** descargas dos cosas, entras en "Mis descargas", las ves listadas y puedes
borrar una.

---

### T07 — PWA instalable

**Qué se hace:** `manifest.webmanifest`, service worker, iconos y pantalla de instalación. Con
instrucciones claras de "Añadir a pantalla de inicio" para Android.

**Criterio de aceptación:** desde el móvil, Chrome ofrece instalar la app; al abrirla desde el icono
se ve a pantalla completa sin barra del navegador.

---

### T08 — Acceso desde fuera de casa

**Qué se hace:** poner la app detrás de un túnel HTTPS para que se pueda abrir desde Bolnuevo.
Token de acceso en la URL, guardado en el navegador. Guía paso a paso.

**Criterio de aceptación:** tu padre abre la URL desde su casa, con sus datos móviles (no WiFi),
y funciona.

---

### T09 — Cookies: Instagram y YouTube

**Qué se hace:** subida de `cookies.txt` desde la app, almacenamiento seguro en `data/`, y guía
para exportarlas una vez. Indicador de estado ("Instagram: conectado ✓").

**Criterio de aceptación:** sin cookies, un enlace de Instagram falla con un mensaje claro; tras
subirlas, el mismo enlace descarga.

---

### T10 — Errores en español y actualización del motor

**Qué se hace:** traducir todos los errores técnicos a frases humanas, y un botón "Actualizar
motor" que actualiza `yt-dlp` sin tocar la consola.

**Criterio de aceptación:** un enlace roto muestra "Ese enlace no es válido, revísalo" y no un
error técnico. El botón de actualizar responde y dice la versión nueva.

---

### T11 — Seguridad y límites

**Qué se hace:** cabeceras de seguridad, límite de intentos con el token, máximo de descargas
simultáneas, validación estricta de todo lo que entra, saneado de nombres de archivo, tests.

**Criterio de aceptación:** la app sigue funcionando igual, y las pruebas automáticas pasan.

---

### T12 — README, documentación y pulido

**Qué se hace:** README completo en la raíz, revisión final de textos, accesibilidad y coherencia.

**Criterio de aceptación:** alguien que no ha visto el proyecto entiende qué es y cómo arrancarlo
leyendo solo el README.

---

### T13 — Arranque invisible y acceso directo

**Qué se hace:** arranque del servidor sin ventana negra (con `pythonw`), acceso directo **"Bájalo"**
en el escritorio y arranque automático al iniciar sesión.

**¿Por qué?** Cuando Chrome ya está abierto, recibe la URL pero Windows no le deja traer la ventana
al frente, así que parece que no ha pasado nada. Al abrir desde un acceso directo del escritorio, el
que lanza el navegador es el Explorador y entonces sí aparece en primer plano. De paso, el usuario
deja de ver una ventana negra que no debe cerrar.

**Criterio de aceptación:** doble clic en el icono "Bájalo" del escritorio → la app aparece delante,
sin ninguna ventana negra de por medio.
