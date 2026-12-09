# Acceso desde fuera de casa

**URL pública:** `https://desktop-s22k5u6.tail6275cd.ts.net`

Esa dirección funciona desde cualquier sitio, con datos móviles o desde otra casa. Está servida
por **Tailscale Funnel**, que hace de portero: recibe la visita por HTTPS y la pasa a la app que
corre en este PC, en el puerto 8000.

---

## La clave de acceso

En casa, la app no pide nada. Desde fuera, **todo** pide una clave.

- La clave se genera sola la primera vez y se guarda en **`data/token.txt`**.
- El servidor la imprime en la consola cada vez que arranca.
- El enlace con la clave ya montada está en **`data/enlace.txt`**.

Ese enlace se abre **una vez**: la clave se guarda en una cookie de un año y la dirección se limpia
sola de la barra. A partir de ahí, el móvil entra sin escribir nada.

> **No compartas el enlace con la clave.** Quien lo tenga puede usar tu app.

---

## Cómo dárselo a otra persona

1. Abre `data/enlace.txt` y copia la línea entera.
2. Mándasela por WhatsApp.
3. Que la abra en Chrome (no en el navegador de dentro de WhatsApp: hay que pulsar "Abrir en Chrome").
4. Después, que la añada a la pantalla de inicio, como cualquier app.

---

## Comandos útiles

| Quiero… | Comando |
|---|---|
| Ver si el túnel está activo | `tailscale funnel status` |
| Volver a activarlo | `tailscale funnel --bg 8000` |
| **Cortar el acceso desde internet** | `tailscale funnel --https=443 off` |
| Ver los equipos de mi red | `tailscale status` |

---

## Cosas que conviene saber

- **El túnel no depende de la app.** Si cierras el servidor, la URL responde con un error 502.
  El túnel sigue configurado y vuelve a funcionar en cuanto arrancas la app.
- **El túnel sobrevive a reinicios** del PC, porque Tailscale lo guarda en su configuración. Lo que
  no sobrevive es la app: hay que arrancarla (T13 lo automatizará).
- **Si cambia el nombre del equipo** en Tailscale, cambia la URL. Se ve con `tailscale status`.
- **El límite de Tailscale Funnel** es de ancho de banda y de puertos (443, 8443, 10000). Para dos
  personas viendo vídeos no es un problema.

---

## Si algo falla

| Síntoma | Qué mirar |
|---|---|
| "No se puede conectar" | ¿Está la app corriendo? Abre `http://127.0.0.1:8000/api/salud` en el PC |
| Error 502 desde fuera | La app está apagada; el túnel está bien |
| Pide la clave otra vez | La cookie se borró o caducó: vuelve a abrir `data/enlace.txt` |
| "Acceso privado" y no tienes el enlace | La clave está en `data/token.txt` |
