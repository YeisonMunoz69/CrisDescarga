<p align="right"><strong>English</strong> · <a href="README.es.md" lang="es">Español</a></p>

<p align="center"><img src="codigo/static/favicon.svg" width="134" alt="The red cloud and download arrow from CrisDescarga"></p>
<h1 align="center">CrisDescarga Studio</h1>
<p align="center">From a playlist to your music library on Windows</p>
<p align="center"><strong>Python · FastAPI · JavaScript · yt-dlp · FFmpeg</strong></p>

The **TRAP** playlist has 66 tracks. In the screenshot, **50 are selected**. You can go through the list, uncheck songs you already have and choose where to save the rest before starting the download.

[![The web interface shows 50 of 66 tracks selected in the TRAP playlist.](docs/screenshots/windows/03-interfaz-web.png)](docs/screenshots/windows/03-interfaz-web.png)

CrisDescarga opens in your browser and processes audio on your computer. You can also search for a song by name or paste a link to a single track. Looking up and downloading tracks requires an internet connection. Once the files are in `Musica`, you can listen offline.

## Getting started on Windows

You'll need Python, FFmpeg and a browser. The setup script offers Python 3.12. The interface was also tested with Python 3.13. Put `ffmpeg.exe` and `ffprobe.exe` on your `PATH` or in a `bin` folder at the root of the project. Some sources also require Node.js or Deno.

If the launcher detects Brave, it tries to open it with the [bundled extension](codigo/extension/). The extension can read Google and YouTube cookies. To run the app without loading it, use the manual instructions below the screenshot.

1. In a fresh copy of the project, run [Configurar-Equipo-Nuevo.bat](Configurar-Equipo-Nuevo.bat). It can install Python and **replaces the `.venv` environment** when setting up dependencies.
2. Run [Cris-Descarga.bat](Cris-Descarga.bat) and keep the console open while you use the app. Start here on subsequent visits.
3. If the browser doesn't open, copy the address next to **Servidor Local**. The screenshot shows `http://127.0.0.1:8000`. If that port is busy, the launcher tries the next ports through 8009.

[![The Windows console displays the local server address, music folder and service status.](docs/screenshots/windows/01-consola-banner.png)](docs/screenshots/windows/01-consola-banner.png)

<details>
<summary><strong>Start the server manually in PowerShell without loading the extension</strong></summary>

From the root of a fresh copy, create the environment and install the [dependencies](codigo/requirements.txt).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\codigo\requirements.txt
```

For each session, run the command below and open `http://127.0.0.1:8000` in your browser. If the port is busy, replace `8000` with a free port in both places. Press `Ctrl+C` in the console to stop the server.

```powershell
.\.venv\Scripts\python.exe -m uvicorn server:app --app-dir .\codigo --host 127.0.0.1 --port 8000
```

</details>

## Choosing tracks and following progress

Select **Analizar** to see the title and available tracks. For a playlist, every track starts out checked. The app remembers your selection as you move between pages. In this example, unchecking 16 tracks changed the button to **Descargar Selección (50)**.

With **Detectar duplicados en Música** enabled, the app compares track titles with filenames in your library. Two recordings can share a title. If you're unsure, select **Cancelar** and check the path shown in the warning before proceeding.

[![The console processes the first two of 50 tracks and reports MP3 conversion, cover art and the lyrics lookup.](docs/screenshots/windows/02-consola-progreso.png)](docs/screenshots/windows/02-consola-progreso.png)

For the first track, **Sin letra disponible** (lyrics unavailable) is followed by **Completado** (complete). The file was saved with its cover art and tags. If the app can't find lyrics, it moves on to the next track.

The example uses MP3 at 320 kbps. You can also save as M4A, FLAC, WAV or Opus. Converting to FLAC or WAV can't restore detail lost when the source was compressed.

## Finding your files

**Biblioteca** lists each file by name, folder and size. Select **Abrir Carpeta** to open File Explorer and play a track in your usual player.

[![Windows File Explorer shows album covers in the Musica folder alongside an open media player.](docs/screenshots/windows/05-carpeta-musica.png)](docs/screenshots/windows/05-carpeta-musica.png)

Playlist folders can sit alongside individual songs. Choose where each selection goes under **Carpeta de Destino**.

| Option | Example destination |
| --- | --- |
| Automático, for a playlist named TRAP | `Musica\TRAP\` |
| Raíz de Música, the main music folder | `Musica\` |
| Subcarpeta personalizada, with Ensayos as its name | `Musica\Ensayos\` |

## Sending a track from the browser

If you're already listening to a track on YouTube or YouTube Music, the extension can send it to the local server from the current tab. The green outlines in the screenshot mark the extension panel and the button next to the video.

[![On Windows, the extension recognizes the current YouTube track and offers to send it to CrisDescarga from the panel or the page.](docs/screenshots/windows/04-extension-youtube.png)](docs/screenshots/windows/04-extension-youtube.png)

The extension requests [permission to read cookies](codigo/extension/manifest.json) and can automatically [send session data](codigo/extension/background.js) to the local server. The server may save it in `codigo/cookies.txt`. Keep this file private and out of version control.

## How the interface talks to the audio engine

The [web interface](codigo/static/app.js) sends the positions of the selected tracks to the [FastAPI server](codigo/server.py). The [audio engine](codigo/music_downloader.py) uses yt-dlp to retrieve each track and FFmpeg to convert it. The browser receives progress updates as the server works.

| Action | Request |
| --- | --- |
| Look up a track or playlist | `POST /api/info` |
| Check the library for matching names | `POST /api/check-duplicates` |
| Submit the selection for processing | `POST /api/download` |
| Follow individual tracks and overall progress | `GET /api/progress/stream` |
| List saved files | `GET /api/library` |

The server processes one selection at a time. If another arrives while a job is active, it returns `409`. Wait for the current job to finish before submitting the next one.

Use CrisDescarga for your own recordings or material you have permission to download.
