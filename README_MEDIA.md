# MOSSH Visual Studio 3.3 — Media Studio y control local

GitHub Pages permite importar imágenes y videos locales sin servidor. Los archivos permanecen en IndexedDB, por origen. Los perfiles de GitHub Pages y localhost son distintos: exporta/importa el perfil si migras y vuelve a cargar los archivos originales.

## Control desde celular
1. Descarga y descomprime el repositorio. Instala Python 3.8+ si no lo tienes.
2. Ejecuta INICIAR_MOSSH.bat o `python mossh_local.py` en PowerShell.
3. Abre el enlace de PC que imprime el programa. Conecta VB-CABLE / CABLE Output y HDMI como antes.
4. Celular y PC en la misma red Wi-Fi privada. Abre en el celular el enlace privado que imprime el servidor. Windows Firewall: permitir solo redes privadas, no públicas. Si la IP no coincide, usa `ipconfig` y `python mossh_local.py --ip 192.168.x.x` con la IP real.
5. Envía archivos, selecciona uno y ajusta escala, rotación, posición, ajuste y estilo. También puedes actualizar el texto frontal.

No necesitas acceso a internet ni un cable de audio nuevo si el audio VirtualDJ ya está funcionando en el PC. El celular no recibe ni transmite el audio del DJ. El servidor HTTP local utiliza una clave aleatoria por ejecución; no lo expongas a internet ni lo uses en redes públicas. No es un servicio multiusuario con autenticación empresarial. Los archivos en tránsito se eliminan tras la confirmación del PC; los definitivos se guardan en IndexedDB. Guarda los originales.

## Límites
MP4/WebM y JPG/PNG/WebP, hasta 150 MiB y 200 archivos; compatibilidad de códec y cuota dependen del navegador. Los videos se reproducen sin sonido. No se importan presets .milk/JSON ejecutables. El modo mixto intercala visuales con la biblioteca Butterchurn existente; los efectos sobre archivos son movimiento, pulso y composición, no conversión a presets MilkDrop.

## Pruebas pendientes en equipo
Reproducir archivo en salida LED, rotar y ajustar, recargar y verificar persistencia, alternar visuales, comprobar audio VirtualDJ, prueba offline y celular en la red privada.

## 3.4: Rendimiento y control móvil
Predeterminado Ligero: máximo 18 FPS y 960×540 de render, ajustado también a la calidad y proporción. Equilibrado 24/1280×720; Alto 30/1920×1080. El ajuste adaptativo usa tiempo de CPU de envío de fotogramas, no medición real de GPU. Vista previa local de la salida separada desactivada por defecto; al activarla se actualiza a 2 FPS. Celular: vista previa opcional JPEG de 320 px de ancho cada 2 s aproximadamente, no streaming; es una reconstrucción del lienzo y el texto, no captura exacta del monitor físico. Solo se genera mientras el celular la solicita. QR generado localmente; contiene la clave privada. No lo publiques. El teléfono no ejecuta Butterchurn ni decodifica videos. Prueba con VirtualDJ y ambas controladoras; no se garantiza rendimiento en un equipo sin medirlo.

## Security: local invitation accounts (development branch)
- Start the desktop launcher, open **Administrar usuarios e invitaciones**, generate a single-use invitation (24 hours), copy it to the DJ, and open it while connected to the private MOSSH staff Wi-Fi. The DJ chooses a username and password (minimum 12 characters). After registration, use the normal QR and log in.
- The QR identifies the PC, not an authorization credential. Remote commands require a server-validated session. The PC-only token is never included in the QR. Administrators use the existing Windows/loopback trust boundary and can suspend users, revoke their sessions and cancel outstanding invitations. Credentials and token hashes are stored in the local application-data SQLite file; back it up securely. Sessions expire after 12 hours. Commands already received by the PC cannot be recalled.
- The LAN transport is HTTP: use ONLY a trusted isolated staff network, never guest Wi-Fi, public networks, port forwarding or Internet exposure. Use a unique password, not a reused one. HTTPS or a trusted VPN is required before any wider rollout.
- GitHub Pages remains a public standalone editor. This branch does NOT provide cloud invitations, cloud login, or a private hosted editor. Those require a separate authentication backend and a protected hosting boundary. No POS or real-estate data is used or modified.
- QA: python installer/test_accounts.py; python mossh_desktop.py --self-test <output>; Windows/Edge integration test installer/test_mobile.py. Validate on a spare PC before updating the live show.
