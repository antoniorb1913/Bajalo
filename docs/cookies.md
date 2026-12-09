# Cookies de sesión (Instagram y YouTube)

## Para qué sirven

Instagram solo enseña la mayoría del contenido a quien ha iniciado sesión. YouTube hace lo mismo con
vídeos restringidos, y a veces pide "confirma que no eres un robot".

Para que el motor pueda descargar esos contenidos hace falta **una sesión iniciada**. En vez de pedir
usuario y contraseña (que habría que guardar, y eso sí es delicado), se usa el `cookies.txt` que
exporta el navegador: es como decirle al motor "hazlo como si fueras yo en mi navegador".

---

## Cómo se exporta (una sola vez)

1. Instala en Chrome la extensión **"Get cookies.txt LOCALLY"** (es la que no manda las cookies a
   ningún servidor).
2. Entra en `instagram.com` y **inicia sesión** con tu cuenta.
3. Con la extensión abierta, pulsa **Export** con el sitio de Instagram seleccionado.
4. Se descarga un archivo `cookies.txt`.

Si además quieres YouTube, repite lo mismo en `youtube.com` y **pega los dos archivos en uno** (basta
con copiar las líneas de uno al final del otro, quitando la cabecera repetida).

---

## Cómo se cargan en Bájalo

1. En el PC, abre `http://127.0.0.1:8000/ajustes.html`.
2. Elige el archivo y pulsa **"Subir cookies"**.
3. Debe aparecer: *"Cookies cargadas (3 KB), del 09/12/2026."*

A partir de ahí, las siguientes descargas ya usan la sesión. **No hay que reiniciar nada.**

Para borrarlas, el mismo botón **"Borrar cookies"**.

---

## Cosas que conviene saber

- **Caducan.** Cuando Instagram vuelva a pedir inicio de sesión, hay que repetir la exportación.
  Se nota porque las descargas de Instagram empiezan a fallar otra vez.
- **Son credenciales.** Quien tenga ese archivo puede entrar en tu cuenta. Vive en `data/cookies.txt`,
  fuera de git, y no se sirve nunca por HTTP.
- **No sirven para contenido privado de otras cuentas.** Solo dan acceso a lo que tu cuenta puede ver.
- **YouTube normalmente no las necesita.** Si un vídeo funciona sin ellas, déjalo así: menos superficie.
