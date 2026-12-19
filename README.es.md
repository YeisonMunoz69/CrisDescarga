<p align="right"><a href="README.md" lang="en">English</a> · <strong>Español</strong></p>

<p align="center"><img src="codigo/static/favicon.svg" width="134" alt="Nube roja con la flecha de descarga de CrisDescarga"></p>
<h1 align="center">CrisDescarga Studio</h1>
<p align="center">De una lista de reproducción a tu biblioteca de música en Windows</p>
<p align="center"><strong>Python · FastAPI · JavaScript · yt-dlp · FFmpeg</strong></p>

La lista **TRAP** tiene 66 canciones. En la captura hay **50 seleccionadas**. Puedes recorrer la lista, quitar las pistas que ya tienes y decidir en qué carpeta guardar las demás antes de iniciar la descarga.

[![En la interfaz web, el contador indica 50 de 66 canciones seleccionadas en la lista TRAP.](docs/screenshots/windows/03-interfaz-web.png)](docs/screenshots/windows/03-interfaz-web.png)

CrisDescarga abre una página en tu navegador y procesa el audio en tu equipo. También puedes buscar una canción por su nombre o pegar el enlace de una sola pista. La consulta y la descarga requieren conexión a internet. Los archivos que guardes en `Musica` se pueden escuchar sin conexión.

## Cómo abrir la aplicación en Windows

Necesitas Python, FFmpeg y un navegador. El asistente ofrece Python 3.12 y la interfaz también se probó con Python 3.13. Deja `ffmpeg.exe` y `ffprobe.exe` en el `PATH` o dentro de una carpeta `bin` en la raíz del proyecto. Para algunas fuentes también necesitarás Node.js o Deno.

Si el iniciador detecta Brave, intenta abrirlo con la [extensión del proyecto](codigo/extension/). Esta puede leer cookies de Google y YouTube. Para usar la aplicación sin cargar la extensión, sigue el inicio manual que aparece debajo de la captura.

1. En una copia nueva del proyecto, ejecuta [Configurar-Equipo-Nuevo.bat](Configurar-Equipo-Nuevo.bat). El asistente puede instalar Python y **reemplaza el entorno `.venv`** al preparar las dependencias.
2. Abre [Cris-Descarga.bat](Cris-Descarga.bat) y deja la consola abierta mientras usas la aplicación. En las siguientes sesiones puedes empezar aquí.
3. Si el navegador no se abre, copia la dirección que aparece junto a **Servidor Local**. En la captura es `http://127.0.0.1:8000`. Si ese puerto está ocupado, el iniciador busca otro hasta el 8009.

[![Consola de Windows con la dirección del servidor local, la carpeta de música y el estado del servicio.](docs/screenshots/windows/01-consola-banner.png)](docs/screenshots/windows/01-consola-banner.png)

<details>
<summary><strong>Inicio manual con PowerShell, sin cargar la extensión</strong></summary>

Desde la raíz de una copia nueva, crea el entorno e instala las [dependencias](codigo/requirements.txt).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\codigo\requirements.txt
```

En cada sesión, ejecuta el siguiente comando y abre `http://127.0.0.1:8000` en el navegador. Si el puerto está ocupado, cambia `8000` por un puerto libre en ambos lugares. Para cerrar el servidor, pulsa `Ctrl+C` en la consola.

```powershell
.\.venv\Scripts\python.exe -m uvicorn server:app --app-dir .\codigo --host 127.0.0.1 --port 8000
```

</details>

## Cómo elegir las pistas y seguir el progreso

Al pulsar **Analizar**, la aplicación muestra el título y las pistas disponibles. Si es una lista, todas aparecen marcadas al principio. La selección se conserva al pasar de página. En el ejemplo, después de desmarcar 16 canciones, el botón cambió a **Descargar Selección (50)**.

Con **Detectar duplicados en Música** activo, la aplicación compara los títulos con los nombres de los archivos de tu biblioteca. Dos grabaciones distintas pueden llamarse igual. Si tienes dudas, pulsa **Cancelar** y revisa la ruta que aparece en el aviso antes de continuar.

[![La consola procesa las dos primeras pistas de una selección de 50 y muestra la conversión a MP3, la carátula y el resultado de la búsqueda de la letra.](docs/screenshots/windows/02-consola-progreso.png)](docs/screenshots/windows/02-consola-progreso.png)

En la primera pista aparece **Sin letra disponible** y, justo después, **Completado**. El archivo quedó guardado con su carátula y sus datos. Si la aplicación no encuentra la letra, pasa a la siguiente pista.

En este ejemplo se eligió MP3 a 320 kbps. También puedes guardar en M4A, FLAC, WAV u Opus. Pasar una grabación a FLAC o WAV no recupera el detalle que se perdió al comprimirla.

## Dónde quedan los archivos

**Biblioteca** muestra el nombre, la carpeta y el tamaño de cada archivo. Con **Abrir Carpeta** puedes verlos en el Explorador de Windows y reproducirlos en tu aplicación habitual.

[![El Explorador de Windows muestra la carpeta Musica con las carátulas de las canciones y un reproductor abierto.](docs/screenshots/windows/05-carpeta-musica.png)](docs/screenshots/windows/05-carpeta-musica.png)

En el Explorador conviven las carpetas de listas y las canciones sueltas. Puedes elegir dónde guardar cada selección en **Carpeta de Destino**.

| Opción | Ejemplo de destino |
| --- | --- |
| Automático, con una lista llamada TRAP | `Musica\TRAP\` |
| Raíz de Música | `Musica\` |
| Subcarpeta personalizada llamada Ensayos | `Musica\Ensayos\` |

## Una canción desde el navegador

Si ya estás escuchando una canción en YouTube o YouTube Music, la extensión permite enviarla al servidor local desde la pestaña actual. En la captura, los dos recuadros verdes señalan el panel de la extensión y el botón que aparece junto al video.

[![En Windows, la extensión reconoce la pista abierta en YouTube y ofrece enviarla a CrisDescarga desde el panel o desde la página.](docs/screenshots/windows/04-extension-youtube.png)](docs/screenshots/windows/04-extension-youtube.png)

La extensión solicita [permiso para leer cookies](codigo/extension/manifest.json) y puede [enviar datos de sesión](codigo/extension/background.js) al servidor local de forma automática. El servidor puede guardarlos en `codigo/cookies.txt`. Mantén ese archivo en privado y fuera del repositorio.

## Cómo se conecta la interfaz con el motor de audio

La [interfaz](codigo/static/app.js) envía al [servidor FastAPI](codigo/server.py) las posiciones de las pistas elegidas. El [motor de audio](codigo/music_downloader.py) usa yt-dlp para obtener cada pista y FFmpeg para convertirla. El navegador recibe los avances mientras trabaja el servidor.

| Acción | Solicitud |
| --- | --- |
| Consultar una pista o una lista | `POST /api/info` |
| Revisar coincidencias en la biblioteca | `POST /api/check-duplicates` |
| Enviar la selección para procesarla | `POST /api/download` |
| Recibir el progreso por pista y el avance total | `GET /api/progress/stream` |
| Consultar los archivos guardados | `GET /api/library` |

El servidor procesa una selección a la vez. Si recibe otra mientras la primera sigue activa, responde con `409`. Espera a que termine el trabajo en curso antes de enviar el siguiente.

Usa CrisDescarga con grabaciones propias o con material que tengas permiso de descargar.
