# AGENTS.md — Reglas del proyecto

> **Este documento se lee al principio de cada sesión, antes de tocar una sola línea de código.**
> Si una instrucción puntual del usuario entra en conflicto con lo que hay aquí, gana el usuario,
> pero se avisa y se propone actualizar este archivo en el mismo momento.

---

## 1. Qué es este proyecto

**Bájalo**: aplicación web instalable (**PWA**) para **descargar vídeo en MP4 y audio en MP3** de
**YouTube, Instagram y Facebook** pegando un enlace.

| Dato | Valor |
|---|---|
| Nombre | **Bájalo** |
| Usuarios reales | Mi padre (vive en Bolnuevo) y mi pareja. ~60 años, sin conocimientos técnicos |
| Uso | Personal y privado. **No** es un servicio público |
| Plataformas | PC con Windows y móvil **Android**, desde el navegador |
| Acceso | Dos hogares distintos → **URL pública con HTTPS**, no vale solo la red local |
| Instalación | PWA: se añade a la pantalla de inicio, sin tiendas de apps |
| Idioma de la interfaz | **Español**, sin excepciones |
| Idioma del código | Inglés para identificadores; comentarios y textos de UI en español |

### 1.1. La regla que manda sobre todas las demás

> **Si una decisión técnica mejora la elegancia pero empeora la simplicidad para una persona
> de 60 años, se descarta. Primero que funcione y se entienda; después que sea bonito por dentro.**

Consecuencias prácticas, que se aplican a cada decisión:

- **Una acción principal por pantalla.** Un campo grande para el enlace y un botón grande.
- **Cero jerga.** Nunca "codec", "bitrate", "H.264", "ffmpeg", "extractor", "HTTP 403".
- **Errores en lenguaje humano.** "Ese enlace no es válido, revísalo" — nunca un traceback.
- **Valores por defecto ya elegidos.** El usuario no debería tener que entender qué es una calidad
  para descargar algo. Ve las opciones solo si las quiere cambiar.
- **Todo lo que se pueda adivinar, se adivina.** Si pega un enlace de YouTube, no le preguntamos
  de qué plataforma es: lo detectamos.
- **Letra grande, botones grandes, contraste alto.** Mínimo 18 px de texto base, objetivos táctiles
  de 48×48 px como mínimo.
- **Nada de estados ambiguos.** Si algo tarda, se ve una barra y un texto que dice qué está pasando.

### 1.2. Regla fija: el repositorio se revisa siempre

> **Cada vez que el usuario dice que ha subido algo, el repositorio se revisa antes de empezar
> nada más.** No se pregunta "¿lo has subido?" ni se da por hecho: se ejecutan las comprobaciones
> del apartado 6.8 y se cuenta el resultado. Esta regla no se olvida ni se salta por prisa.

---

## 2. Stack tecnológico — decisión y por qué

### 2.1. Decisión

| Capa | Tecnología | Versión |
|---|---|---|
| Motor de descarga | **yt-dlp** (Python) | última estable |
| Conversión / unión | **ffmpeg** (ya instalado en el equipo) | 7+ |
| Backend / API | **FastAPI** + **uvicorn** | última estable |
| Frontend | **HTML + CSS + JavaScript vanilla** (módulos ES) | — |
| Instalable | **PWA**: manifest + service worker | — |
| Historial | **JSON** en `data/historial.json` | — |
| Servidor | **PC del usuario + túnel HTTPS** (migrable a mini PC) | — |
| Tests | **pytest** + `httpx` | — |

**Sin build step, sin `node_modules`, sin frameworks de frontend, sin base de datos.**

### 2.2. Por qué este stack y no otro

Este proyecto tiene una particularidad que decide todo: **el único componente realmente difícil es
la extracción del vídeo, y eso lo hace `yt-dlp`, que es Python.** A partir de ahí, la elección es
casi obligada:

- **Backend en Python (FastAPI).** `yt-dlp` se usa como **biblioteca**, no como programa externo.
  Eso permite engancharse a sus *progress hooks* y tener progreso real (porcentaje, velocidad, ETA)
  sin parsear texto de consola, sin procesos hijos y sin adivinar cuándo termina. Un backend en
  Node obligaría a lanzar `yt-dlp.exe` como subproceso y leer su salida de texto: más frágil, más
  lento y con más piezas que se rompen.
- **FastAPI y no Flask/Django.** Es asíncrono (aguanta bien descargas largas sin bloquear la UI),
  valida datos de entrada de serie y genera documentación automática de la API. Django traería ORM,
  admin y plantillas que aquí no se usan: peso sin beneficio.
- **Frontend vanilla y no React/Vue.** La app tiene una pantalla principal, una de historial y un
  par de ajustes. Un framework añadiría compilación, dependencias, actualizaciones y ~150 KB de
  JavaScript para un móvil de hace cinco años. Con vanilla son ~15 KB, carga instantánea y no hay
  nada que se rompa al actualizar. **Para este tamaño, el framework es el riesgo, no la solución.**
- **PWA y no app nativa.** Funciona en PC y móvil con un solo código, se actualiza sola al recargar
  y evita las tiendas de aplicaciones (que además rechazan esta categoría de app). Una app nativa
  Android dejaría fuera el PC.
- **JSON y no SQLite.** El historial son decenas de registros, no millones. Un JSON se puede abrir,
  leer y arreglar con el bloc de notas. La base de datos sería infraestructura para un problema
  que no existe.
- **Servidor propio en casa y no Netlify/Vercel.** Las plataformas serverless tienen límites
  (respuesta de 6–20 MB, ejecución de 60 s, sin disco) que hacen imposible descargar un vídeo.
  Además, una IP doméstica descarga mejor que una de datacenter.

**Consumo estimado:** ~60–80 MB de RAM en reposo, CPU casi nula salvo al convertir audio, que es
cuando ffmpeg trabaja. Es un proceso ligero que puede quedarse encendido todo el día.

### 2.3. Prohibiciones explícitas

- ❌ **Nada de dependencias que no estén justificadas.** Cada `pip install` nuevo hay que defenderlo.
- ❌ **Nada de CDNs ni recursos externos** (fuentes, iconos, librerías por `<script src="http...">`).
  Todo se sirve desde el propio servidor: así funciona sin internet y no depende de terceros.
- ❌ **Nada de `shell=True`, `eval`, `exec`** ni construcción de comandos por concatenación de texto.
- ❌ **Nada de telemetría, analítica ni llamadas a servicios externos** que no sean las propias
  plataformas de las que se descarga.
- ❌ **Nada de subir a git** la carpeta `downloads/`, `data/` ni `.venv/`.

---

## 3. Arquitectura y estructura de carpetas

```
/
├── AGENTS.md                  ← este documento
├── README.md                  ← qué es, cómo se instala, cómo se usa
├── requirements.txt           ← dependencias de ejecución, con versiones fijadas
├── requirements-dev.txt       ← pruebas y lint (solo desarrollo)
├── instalar.bat               ← instalación de primera vez (doble clic)
├── iniciar.bat                ← arranque del día a día (doble clic)
├── run.py                     ← arranque real: espera al puerto y abre el navegador
├── .gitignore
├── pytest.ini                 ← configuración de las pruebas
├── .github/workflows/ci.yml   ← formato, lint y pruebas en cada push
│
├── app/                       ← backend
│   ├── __init__.py
│   ├── main.py                ← aplicación FastAPI y rutas HTTP
│   ├── config.py              ← rutas, constantes y ajustes
│   ├── downloader.py          ← única capa que habla con yt-dlp
│   ├── jobs.py                ← gestor de descargas en curso
│   ├── engine.py              ← versión y actualización del motor
│   ├── security.py            ← validación de enlaces y clave de acceso
│   ├── limits.py              ← límite de intentos fallidos
│   ├── cookies.py             ← cookies de sesión (Instagram/YouTube)
│   ├── errors.py              ← errores traducidos a mensajes en español
│   ├── storage.py             ← historial de descargas
│   └── logs.py                ← registro con fecha y rotación
│
├── web/                       ← frontend
│   ├── index.html             ← pantalla principal
│   ├── app.js
│   ├── ajustes.html           ← cookies (el enlace solo aparece en el PC)
│   ├── ajustes.js
│   ├── styles.css
│   ├── manifest.webmanifest   ← PWA
│   ├── sw.js
│   ├── icons/
│   └── js/
│       └── avisos.js          ← avisos al pie del campo y flotante
│
├── tests/                     ← pruebas automáticas (pytest)
│
├── tools/
│   ├── make_icons.py          ← genera los iconos desde tools/logo.png
│   ├── logo.png               ← el diseño original del icono
│   └── humo.py                ← comprobación de punta a punta contra un servidor vivo
│
├── docs/
│   ├── tareas.md              ← listado y estado de todas las tareas
│   ├── HISTORIAL.md           ← registro detallado de lo confirmado
│   ├── acceso-remoto.md       ← túnel, clave y cómo dárselo a otra persona
│   └── cookies.md             ← exportar y cargar cookies
│
├── downloads/                 ← almacén temporal de reserva (ignorado por git)
└── data/                      ← historial, clave y cookies (ignorado por git)
```

**Reglas de arquitectura:**

- **Una sola capa habla con `yt-dlp`**: `downloader.py`. Si mañana cambia la librería o se cambia de
  motor, solo se toca ese archivo.
- **Las rutas HTTP no contienen lógica de negocio.** `main.py` valida, llama y responde.
- **Los errores técnicos se traducen una sola vez**, en `errors.py`, a frases que entienda un
  usuario de 60 años.
- **El frontend no sabe nada de `yt-dlp`.** Solo habla con la API.

---

## 4. Seguridad — el proyecto tiene que ser robusto

Aunque sea de uso personal, se trata como si fuese público: la app está expuesta a internet y
cualquiera que encuentre la URL podría intentar llegar a ella.

- **HTTPS obligatorio.** La app vive detrás de un túnel con TLS. Además, una PWA solo se puede
  instalar si la web va por HTTPS.
- **Token de acceso obligatorio.** Una clave larga y aleatoria va dentro del enlace que se abre una
  vez en el móvil y se guarda en el navegador. Sin fricción para el usuario, pero sin dejar la app
  abierta a cualquiera que encuentre la URL.
- **Límite de intentos fallidos**, para que nadie pueda adivinar el token a base de probar.
- **Lista blanca de dominios.** Solo se aceptan enlaces de YouTube, Instagram y Facebook. No es una
  app de descargas genérica, y aceptar cualquier URL abre la puerta a SSRF.
- **Validación estricta de toda entrada**: esquema `https`, longitud máxima, sin redirecciones a
  IPs privadas.
- **Nunca se sirve un archivo por ruta**: se sirve por identificador de descarga, y el servidor
  resuelve la ruta real. Así no hay *path traversal*.
- **Saneado de nombres de archivo**: nada de caracteres raros, rutas largas ni nombres reservados
  de Windows (`CON`, `PRN`, `AUX`...).
- **Límites**: tamaño máximo de subida (cookies), máximo de descargas simultáneas, cola con espera.
- **Cabeceras de seguridad** en todas las respuestas: `Content-Security-Policy`,
  `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`.
- **Sin secretos en el repositorio.** Todo lo local va en `data/` y está en `.gitignore`.
- **Dependencias fijadas** en `requirements.txt` y actualizadas a conciencia, no a ciegas.

---

## 5. Calidad de código

Lo que se espera de cada archivo que se escriba, como lo haría alguien con 20 años de oficio:

- **Nombres que se explican solos.** `descargar_audio()` no; `download_audio()` sí. En inglés para
  código, en español para lo que ve el usuario.
- **Funciones cortas y con una sola responsabilidad.** Si una función necesita un comentario para
  explicar qué hace por dentro, probablemente hay que partirla.
- **Comentarios que explican el *porqué*, nunca el *qué*.** El código ya dice qué hace.
- **Sin números y textos mágicos**: constantes con nombre en `config.py`.
- **Tipos en Python** (`str`, `Path`, dataclasses) y funciones puras donde se pueda.
- **Manejo de errores explícito.** Nada de `except: pass`. Un error inesperado se registra en el log
  y se convierte en un mensaje claro para el usuario.
- **Refactorizar cuando toca, no cuando apetece.** Antes de reescribir algo que funciona, se avisa.
- **Formato y lint**: `ruff format` y `ruff check` antes de dar una tarea por terminada.
- **Sin código muerto ni comentado.** Lo que no se usa, se borra; para eso está git.

---

## 6. Flujo de trabajo (obligatorio)

Este es el bucle de trabajo. **No se salta ningún paso.**

### 6.1. Al empezar cada sesión

1. Leer `AGENTS.md` (este documento) — **siempre, antes de nada**.
2. Leer `docs/tareas.md` para saber en qué punto estamos.
3. Leer `docs/HISTORIAL.md` para no repetir ni contradecir decisiones ya tomadas.
4. Proponer la siguiente tarea pendiente y esperar confirmación para empezar.

### 6.2. `docs/tareas.md` — el listado

Se crea al principio del proyecto con **todas las tareas**, ordenadas y con identificador (`T01`,
`T02`...). Cada tarea tiene: id, nombre corto, descripción, estado y rama asociada.

Estados posibles: `pendiente` · `en curso` · `esperando validación` · `✅ confirmada` · `❌ bloqueada`.

### 6.3. Terminar una tarea

Cuando una tarea está implementada, **no se marca como terminada por mi cuenta**. Se dice así:

```
✅ Tarea T03 terminada: <nombre>

Cómo comprobarlo:
1. <paso exacto>
2. <paso exacto>
3. <paso exacto>

Deberías ver: <resultado esperado, con detalle>
Si no aparece: <qué podría fallar y qué mirar>

¿Todo Ok?
```

La comprobación tiene que estar pensada para **alguien que no es técnico**: pasos numerados, qué
botón pulsar, qué texto exacto debe aparecer.

### 6.4. La confirmación

- Si el usuario responde **"si"**, **"sí"** o **"todo bien"** → la tarea está confirmada:
  1. Se marca `✅ confirmada` en `docs/tareas.md`.
  2. Se añade la entrada completa en `docs/HISTORIAL.md` (ver 6.5).
  3. Se entrega el bloque de git (ver 6.6).
- Si responde **cualquier otra cosa** → la tarea **no** se confirma. Se corrige sobre la misma rama
  y se vuelve a pedir la comprobación. No se abre tarea nueva para un arreglo de la misma tarea.
- **Nunca se da una tarea por buena sin que el usuario lo haya dicho explícitamente.**

### 6.5. `docs/HISTORIAL.md` — el registro detallado

Una entrada por tarea confirmada, con **exactamente estos cinco campos**:

```markdown
## T03 — <Nombre de la tarea>

1. **Nombre:** <nombre de la tarea>
2. **¿Qué hace y por qué?:** <qué se ha construido y qué problema resuelve>
3. **Dónde verlo (archivo y líneas):** `app/main.py` (líneas 42–78), `web/app.js` (líneas 10–35)
4. **Cómo comprobar que funciona:** <los mismos pasos que se dieron al usuario>
5. **Fecha de creación:** 2026-12-09
```

Las líneas de código se indican **de verdad**: se comprueban al escribir la entrada, no se estiman.

### 6.6. Git, ramas y PR (lo hace el usuario; yo solo indico)

**Una tarea = una rama = una PR.** Convención de nombres:

| Tipo | Formato | Ejemplo |
|---|---|---|
| Funcionalidad | `feat/T03-nombre-corto` | `feat/T03-pantalla-principal` |
| Arreglo | `fix/T07-error-mp3` | `fix/T07-error-mp3` |

Al terminar y confirmar una tarea, se entrega un bloque listo para copiar y pegar:

1. **Nombre de la rama** a crear.
2. **Comandos exactos**: crear rama, añadir archivos, commit y push.
3. **Mensaje de commit** en formato Conventional Commits (`feat: ...`, `fix: ...`, `docs: ...`).
4. **Título y descripción de la PR**, con el número `#N`.

> **Nota sobre la numeración:** el `#número` de una PR **lo asigna GitHub automáticamente**, no se
> elige. Por eso se usan dos numeraciones distintas y no se mezclan: **`T03`** es la tarea (nuestra)
> y **`#12`** es la PR (de GitHub). En `HISTORIAL.md` se anota el número real cuando exista; hasta
> entonces se pone `PR pendiente`.

**Recomendación de orden (la que aplica un senior):** crear la rama **antes** de empezar la tarea,
no después. Así todo el trabajo de esa tarea nace y muere en su rama, y `main` queda siempre limpio.

### 6.7. Tags y releases

Sí, pero **mínimos y sin ceremonia**:

- **Etiquetas ligeras** (`git tag v0.1.0`) en hitos, no en cada tarea: `v0.1.0` cuando la app ya
  descarga algo, `v1.0.0` cuando esté estable y validada para el uso real.
- **Releases en GitHub**: no hace falta escribirlas a mano; basta con crear el tag desde la interfaz
  y GitHub genera la release con el zip del código. Útil como "punto de retorno" si algo se rompe.
- No se usan para nada más. Es un proyecto de casa, no un producto con versionado semántico estricto.

### 6.8. Cuando el usuario dice que ya está subido

Después de que el usuario avise de que ha subido, mergeado y borrado la rama, **no se da por
supuesto: se comprueba**. El agente revisa el repositorio de verdad y reporta el resultado antes de
empezar la siguiente tarea.

Primero `git fetch --all --prune`. Después, estas comprobaciones:

| Comprobación | Comando | Debe dar |
|---|---|---|
| `main` al día | `git status -sb` | `## main...origin/main`, sin `ahead` ni `behind` |
| El trabajo está en `main` | `git log --oneline -5` | aparece el commit (o el merge de la PR) |
| La rama se borró | `git branch -a` | no queda ninguna `feat/Txx-...` |
| Sin cambios sin subir | `git diff --stat HEAD origin/main` | vacío |
| Nada que debiera estar ignorado | `git ls-tree -r --name-only origin/main` | sin `.venv`, `downloads`, `data`, `.tmp` ni cachés |
| Archivos esperados | ídem | están `README.md`, `AGENTS.md`, `docs/`, `app/`, `web/` |

Después:

1. Se anota el **número real de PR** en `docs/HISTORIAL.md`. Sale del mensaje del merge commit:
   `Merge pull request #N from usuario/rama`.
2. Se reporta al usuario en una tabla corta: comprobación y resultado.
3. Si algo no cuadra, se avisa y **no se empieza la tarea siguiente** hasta resolverlo.

---

## 7. Cómo se comunica el agente con el usuario

- **En español**, siempre, aunque el código esté en inglés.
- **El usuario es programador web junior.** No hace falta explicar qué es una consola, un puerto o
  una petición HTTP; sí explicar las decisiones de arquitectura y el porqué de cada una.
- **Explicar qué se ha hecho y por qué**, en ese orden. Si se tomó una decisión discutible, se dice
  y se justifica; no se esconde.
- **Sin jerga innecesaria.** Si hay que usar un término técnico, se explica entre paréntesis.
- **Nada de muros de texto.** Resumen primero, detalle después.
- **Honestidad por delante.** Si algo no funciona, no está probado o tiene un riesgo, se dice
  claramente. Nunca se afirma que algo funciona sin haberlo comprobado.
- **No se amplía el alcance sin preguntar.** Si al implementar algo se ve una mejora evidente, se
  propone como tarea nueva, no se cuela en la actual.
- **Antes de tocar algo que ya funciona**, se avisa.

---

## 8. Límites legales y de contenido

- El proyecto es para **uso personal y privado**. Queda escrito en el README y en la app.
- Se descarga contenido **público y accesible**. No se implementa nada para saltar **DRM** de pago
  (Netflix, Disney+, Prime Video, etc.): eso queda fuera del proyecto y no se hace.
- No se construye ninguna función para **redistribuir** contenido descargado.
- La app incluye un aviso visible y discreto de "uso personal".

---

## 9. Definición de "terminado"

Una tarea solo está terminada cuando se cumple **todo** esto:

- [ ] Funciona en PC (Chrome o Edge) y en el móvil Android.
- [ ] El usuario lo ha comprobado y ha dicho "sí" o "todo bien".
- [ ] `python -m pytest` en verde, y `python tools/humo.py --descarga` también (la descarga real de
      punta a punta; es la comprobación que detecta lo que las pruebas unitarias no ven).
- [ ] No hay errores en consola ni tracebacks en la ventana del servidor.
- [ ] Los mensajes de error que puede ver el usuario están en español y se entienden.
- [ ] `ruff format` y `ruff check` pasan limpios.
- [ ] Está marcada en `docs/tareas.md` y registrada en `docs/HISTORIAL.md`.
- [ ] Está en su rama, con commit y PR indicados.

---

## 10. Decisiones cerradas

1. **Formato:** web + PWA. Descartadas las apps nativas y los TV Box (Android TV mata los procesos).
2. **Móviles:** Android. iPhone queda fuera del alcance.
3. **Nombre:** **Bájalo**.
4. **Usuarios:** el padre (Bolnuevo) y la pareja. Dos hogares distintos, no una sola red local.
5. **Acceso:** desde fuera de casa, con URL pública HTTPS.
6. **Despliegue inicial:** el PC del usuario, gratis, para construir y probar.
   **Destino final:** un mini PC dedicado (~80 € de segunda mano) o, si no, un VPS (~5 €/mes).
   El código es idéntico; migrar es copiar la carpeta y arrancar.
7. **Dónde se guardan los archivos:** en la **carpeta Descargas real de Windows**, la que está
   registrada en `...\Explorer\User Shell Folders\{374DE290-123F-4565-9164-39C4925E467B}`. Puede
   estar en otra unidad y con otro nombre (`D:\Users\MSI-PC\Download` en este equipo, en singular),
   así que **nunca se supone `~/Downloads`**: se pregunta a Windows. Nunca dentro del proyecto;
   `downloads/` es solo el almacén de reserva.
8. **Instagram:** cookies exportadas una vez por el usuario, con guía paso a paso.
9. **Ciclo de vida del archivo:** el servidor siempre baja el vídeo primero (el móvil no puede
   descargar de YouTube por sí solo). Si la descarga se pidió desde el PC, el archivo se queda en la
   carpeta de Descargas. Si se pidió desde el móvil, se borra del PC en cuanto el móvil lo ha
   recibido entero. Si la entrega falla a medias, **no se borra**: queda para reintentar.
10. **Puerta de acceso:** desde el propio ordenador no se pide clave. En cuanto se entra por un
    dominio público, **todo** exige la clave, salvo la pantalla de acceso. La clave se genera sola
    la primera vez y vive en `data/token.txt`. Se comprueba por cookie (un año) o por `?t=`, y en
    ese caso se cambia por la cookie y se limpia la URL.
11. **Cómo se distingue "dentro" de "fuera":** por la cabecera `Host`, nunca por la IP del cliente.
    Con un túnel de por medio, el cliente siempre parece local porque el túnel conecta desde
    127.0.0.1; el `Host` sí conserva el dominio público.

---

## 11. Riesgos conocidos y cómo se mitigan

| Riesgo | Mitigación |
|---|---|
| El servidor está apagado y el usuario ve "no funciona" | Mensaje claro + arranque automático al iniciar sesión |
| YouTube pide verificación desde una IP no doméstica | Cookies de una cuenta real (T09) |
| Instagram bloquea sin sesión | Cookies (T09) |
| `yt-dlp` se rompe cuando las plataformas cambian algo | Aviso de actualización dentro de la app (T10) |
| El token se filtra | Rotación del token y límite de intentos fallidos |
| Alguien abusa de la URL pública | Token + límite de descargas simultáneas + lista blanca de dominios |
| El disco se llena de vídeos | Aviso de espacio y pantalla de descargas con borrado (T06) |
