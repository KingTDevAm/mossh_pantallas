# MOSSH Visual Studio 3.7.0 · KingTdev

## Esta noche: ejecutar sin esperar a publicar el instalador
1. Cierra MOSSH anterior (incluido su lanzador local). No desinstales, no borres los datos del navegador.
2. Descomprime el paquete COMPLETO en una carpeta nueva. Ejecuta INICIAR_MOSSH.bat (requiere Python 3.8+). Abre la dirección de PC que aparece, en el mismo navegador y perfil usados antes, con localhost:8080. Si el navegador predeterminado es distinto, copia la dirección al anterior. Los archivos se guardan por origen y perfil; no se copian desde GitHub Pages.
3. En el PC, configura el tamaño lógico de salida para que coincida con el raster de las controladoras. Usa Proyectar y F en la ventana LED. Las capas son porcentajes de un único lienzo HDMI; no crean dos ventanas físicas independientes.
4. En Mis visuales, carga MP4/WebM o imágenes (o reutiliza tu biblioteca local); en Composición libre elige Capa 1, archivo, posición y tamaño. Arriba/Abajo son mitades, no posiciones fijas del equipo. Ajusta X/Y/ancho/alto en porcentaje o arrastra el recuadro y su esquina. Aplica capa en directo.
5. Elige Capa 2 y otro archivo. Aplica. La capa 2 se dibuja encima de la capa 1 cuando se superponen. Ajustar una capa del mismo archivo no reinicia su reproducción. Los videos son silenciados; el audio del DJ sigue por su conexión habitual.
6. En el celular, abre el enlace privado del lanzador desde la misma Wi-Fi. En Biblioteca puedes importar archivos y en En directo tienes Composición libre. El plano es un borrador geométrico, no una previsualización de contenido decodificado. El monitor opcional muestra una captura aproximada cada 2–3 s. No compartas la clave fuera de la red privada.
7. Retirar esta capa elimina solo esa capa. Volver al modo original restaura Butterchurn/branding. El diseño de cada capa se conserva en localStorage, pero no se proyecta automáticamente al reiniciar. Puedes volver a aplicar cada capa. Los shows anteriores no guardan estas nuevas capas.
8. Si ves poca fluidez, usa videos H.264 MP4 720p/30fps o WebM compatibles, modo ligero y desactiva la vista previa PC/móvil. Comprueba VirtualDJ, dos videos, apagón y salida física antes de empezar.

## Subir a GitHub (solo archivos modificados)
Extrae el paquete CAMBIOS encima de una copia del repositorio original (commit fe794f067d9870df180146282ae85f5f8c804de6). Conserva subcarpetas, incluida .github. Si ya hay cambios posteriores, compara antes de sobrescribir.
Desde la raíz:
    git status
    git add -A
    git commit -m "MOSSH 3.7.0 - compositor libre de video"
    git push origin main

GitHub Actions queda configurado para probar los archivos y generar el instalador 3.7.0 si la compilación y la integración pasan. Esta entrega no contiene EXE compilado ni modifica GitHub. No desinstales el anterior hasta validar.

## Validación y regreso
- Pruebas locales ejecutadas: Node 4/4 (normalización, capas independientes, recorte, persistencia, operación cancelada y apagón); self-test Python del servidor OK; sintaxis JS/Python OK.
- Integración con dos videos reales: se entrega tests/test_mapping.py y los dos clips de prueba. El Chromium de este entorno no pudo iniciar (archivo ejecutable interno ausente). Pendiente ejecutar en Edge/Windows y validar los LED físicos. En Windows con Node y Python:
    node --test tests/test_mapping.mjs
    py -m pip install playwright
    py tests/test_mapping.py
- Nunca borres los datos locales para volver atrás. Cierra la nueva versión y abre la anterior. Se mantienen las claves originales de biblioteca, perfiles y playlists. Si cambias de navegador, origen o perfil, conserva y vuelve a importar originales si hace falta.
