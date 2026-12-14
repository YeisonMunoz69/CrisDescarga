#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎧 Servidor Web Local para el Descargador de Música — Untitled Music Studio
==========================================================================
API moderna en FastAPI con Server-Sent Events (SSE), soporte para apagado
seguro con limpieza de archivos parciales, detección de duplicados en la biblioteca,
y descarga selectiva de playlists.
"""

import os
import sys
import json
import glob
import shutil
import signal
import socket
import asyncio
import threading
import subprocess
import tempfile
import webbrowser
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any

# Configuración de encoding para consola Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

import uvicorn
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Importar el motor de descarga y reportero de consola
from music_downloader import (
    MusicDownloader,
    DownloadConfig,
    ProgressEvent,
    AudioFormat,
    AudioQuality,
    PlaylistFolderMode,
    DEFAULT_OUTPUT_DIR,
    clean_song_title,
    check_and_ensure_dependencies,
    get_ffmpeg_directory,
    console_reporter,
    print_youtube_banner,
)

# Referencia global al bucle de eventos principal
MAIN_EVENT_LOOP: Optional[asyncio.AbstractEventLoop] = None

# Cola de eventos para Server-Sent Events (SSE)
progress_subscribers: List[asyncio.Queue] = []
current_download_state: Dict[str, Any] = {
    "is_active": False,
    "current_query": None,
    "last_event": None,
    "cancel_requested": False,
}

# Directorio de archivos estáticos
STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestión de ciclo de vida de FastAPI para capturar el bucle de eventos principal."""
    global MAIN_EVENT_LOOP
    MAIN_EVENT_LOOP = asyncio.get_running_loop()
    yield


# Inicializar aplicación FastAPI
app = FastAPI(
    title="CrisDescarga",
    version="2.1.0",
    lifespan=lifespan,
)

# Habilitar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Modelos de Datos de la API (Pydantic)
# ============================================================================

class InfoRequest(BaseModel):
    query: str
    cookies: Optional[List[Dict[str, Any]]] = None


class DownloadRequest(BaseModel):
    query: str
    format: str = "mp3"
    quality: str = "320"
    playlist_mode: str = "auto"
    custom_subfolder: Optional[str] = None
    clean_titles: bool = True
    embed_thumbnail: bool = True
    embed_metadata: bool = True
    selected_indices: Optional[List[int]] = None  # 1-indexed list of selected playlist tracks
    cookies: Optional[List[Dict[str, Any]]] = None


class CheckDuplicatesRequest(BaseModel):
    titles: List[str]


class OpenFolderRequest(BaseModel):
    subfolder: Optional[str] = None


class ShutdownRequest(BaseModel):
    force: bool = False


class SyncCookiesRequest(BaseModel):
    cookies: List[Dict[str, Any]]


_YOUTUBE_AUTH_COOKIE_NAMES = {
    "LOGIN_INFO",
    "SID",
    "HSID",
    "SSID",
    "APISID",
    "SAPISID",
    "__Secure-1PSID",
    "__Secure-3PSID",
    "__Secure-1PAPISID",
    "__Secure-3PAPISID",
}


def _has_auth_cookies_in_list(cookie_list: List[Dict[str, Any]]) -> bool:
    return any((c.get("name") in _YOUTUBE_AUTH_COOKIE_NAMES and c.get("value")) for c in cookie_list)


def _cookie_file_has_auth(cookie_path: Path) -> bool:
    if not cookie_path.is_file():
        return False
    try:
        content = cookie_path.read_text(encoding="utf-8", errors="ignore")
        for line in content.splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 7 and parts[5] in _YOUTUBE_AUTH_COOKIE_NAMES and parts[6].strip():
                return True
    except Exception:
        pass
    return False


def save_cookies_netscape(cookie_list: List[Dict[str, Any]]) -> Optional[Path]:
    """Convierte cookies del navegador a formato Netscape para que yt-dlp omita restricciones."""
    if not cookie_list:
        return None
    try:
        cookie_path = (Path(__file__).resolve().parent / "cookies.txt").resolve()
        # No sobrescribir un cookies.txt autenticado con cookies anónimas de otro perfil
        if not _has_auth_cookies_in_list(cookie_list) and _cookie_file_has_auth(cookie_path):
            return cookie_path

        lines = [
            "# Netscape HTTP Cookie File",
            "# https://curl.haxx.se/rfc/cookie_spec.html",
            "# Auto-generated by CrisDescarga Browser Extension",
            "",
        ]
        for c in cookie_list:
            domain = str(c.get("domain", "")).replace("\r", "").replace("\n", "").replace("\t", "")
            flag = "TRUE" if domain.startswith(".") else "FALSE"
            path = str(c.get("path", "/")).replace("\r", "").replace("\n", "").replace("\t", "")
            secure = "TRUE" if c.get("secure") else "FALSE"
            expiry = str(int(c.get("expirationDate") or 2147483647))
            name = str(c.get("name", "")).replace("\r", "").replace("\n", "").replace("\t", "")
            value = str(c.get("value", "")).replace("\r", "").replace("\n", "").replace("\t", "")
            if name and domain:
                lines.append(f"{domain}\t{flag}\t{path}\t{secure}\t{expiry}\t{name}\t{value}")

        cookie_path.write_text("\n".join(lines), encoding="utf-8")
        return cookie_path
    except Exception as e:
        print(f"[Cookies]: Error al guardar cookies.txt: {e}", file=sys.stderr)
        return None

# ============================================================================
# Helpers de Eventos, Limpieza y Streaming
# ============================================================================

def clean_partial_files():
    """Busca y elimina archivos parciales o temporales (.part, .ytdl, .temp) en la carpeta Musica."""
    if not DEFAULT_OUTPUT_DIR.exists():
        return
    
    patterns = ["**/*.part", "**/*.ytdl", "**/*.temp", "**/*.tmp"]
    for pattern in patterns:
        for filepath in DEFAULT_OUTPUT_DIR.glob(pattern):
            try:
                if filepath.is_file():
                    filepath.unlink()
            except Exception as e:
                print(f"[Limpieza parcial]: No se pudo borrar {filepath}: {e}", file=sys.stderr)


async def broadcast_event(data: Dict[str, Any]):
    """Envía un evento JSON a todos los clientes web conectados por SSE."""
    current_download_state["last_event"] = data
    dead_queues = []
    
    for queue in progress_subscribers:
        try:
            await queue.put(data)
        except Exception:
            dead_queues.append(queue)
            
    for dq in dead_queues:
        if dq in progress_subscribers:
            progress_subscribers.remove(dq)


def _emit_sse_payload(payload: Dict[str, Any]) -> None:
    """Actualiza el último evento de forma síncrona y lo difunde por SSE si el loop está activo."""
    current_download_state["last_event"] = payload
    if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
        try:
            asyncio.run_coroutine_threadsafe(broadcast_event(payload), MAIN_EVENT_LOOP)
        except Exception as e:
            print(f"[Error emitiendo evento SSE]: {e}", file=sys.stderr)


def progress_event_bridge(event: ProgressEvent):
    """Puente seguro entre el callback de MusicDownloader, la consola local y el cliente web."""
    global MAIN_EVENT_LOOP

    # 1. Reportar en tiempo real a la consola del servidor
    console_reporter.handle_event(event)

    # 2. Si se solicitó cancelar, emitir estado
    if current_download_state["cancel_requested"]:
        return

    # 3. Mapear estado al protocolo esperado por el frontend web
    status_es = event.status
    if event.status == "extracting":
        status_es = "analizando"
    elif event.status in ("starting", "session_start", "stream_finished"):
        status_es = "iniciando"
    elif event.status == "downloading":
        status_es = "descargando"
    elif event.status in ("converting", "conversion_completed", "tagging", "tagging_completed", "lyrics"):
        status_es = "procesando"
    elif event.status in ("finished", "finished_item"):
        status_es = "completado"
    elif event.status == "error":
        status_es = "error"

    event_payload = {
        "status": status_es,
        "song_title": event.song_title,
        "percent": round(event.percent, 1),
        "percent_str": event.percent_str,
        "speed_str": event.speed_str,
        "eta_str": event.eta_str,
        "downloaded_bytes": event.downloaded_bytes,
        "total_bytes": event.total_bytes,
        "current_item": event.current_item,
        "total_items": event.total_items,
        "playlist_title": event.playlist_title,
        "error_message": event.error_message,
        "file_path": event.file_path,
        "overall_percent": round(event.overall_percent, 1),
        "detail": event.detail,
    }
    
    _emit_sse_payload(event_payload)


def run_download_task(request: DownloadRequest):
    """Ejecuta el proceso de descarga en segundo plano con soporte para filtrado de playlists."""
    global MAIN_EVENT_LOOP
    current_download_state["is_active"] = True
    current_download_state["current_query"] = request.query
    current_download_state["cancel_requested"] = False

    try:
        if request.cookies:
            save_cookies_netscape(request.cookies)

        config = DownloadConfig(
            output_dir=DEFAULT_OUTPUT_DIR,
            audio_format=AudioFormat(request.format.lower()),
            audio_quality=AudioQuality(request.quality),
            embed_thumbnail=request.embed_thumbnail,
            embed_metadata=request.embed_metadata,
            clean_filenames=request.clean_titles,
            playlist_folder_mode=PlaylistFolderMode(request.playlist_mode.lower()),
            custom_subfolder=request.custom_subfolder,
        )

        downloader = MusicDownloader(config=config, progress_callback=progress_event_bridge)
        
        result = downloader.download(
            request.query,
            selected_indices=request.selected_indices,
            cancel_check=lambda: current_download_state["cancel_requested"],
        )

        is_ok = bool(result.get("success"))
        final_payload = {
            "status": "completado" if is_ok else "error",
            "result": result,
            "song_title": "Descarga completada con éxito" if is_ok else "Hubo inconvenientes en la descarga",
            "error_message": None if is_ok else (result.get("error") or "No se pudo completar la descarga."),
            "percent": 100.0 if is_ok else 0.0,
            "percent_str": "100%" if is_ok else "0%",
            "overall_percent": 100.0 if is_ok else 0.0,
        }
        
        _emit_sse_payload(final_payload)

    except Exception as ex:
        clean_partial_files()
        error_payload = {
            "status": "error",
            "error_message": str(ex),
            "song_title": "Error en el proceso de descarga",
        }
        _emit_sse_payload(error_payload)
    finally:
        current_download_state["is_active"] = False


# ============================================================================
# Endpoints de la API
# ============================================================================

@app.get("/api/status")
async def get_system_status():
    """Devuelve el estado de dependencias del sistema y descargas activas."""
    deps_ok = check_and_ensure_dependencies()
    return {
        "dependencies_ok": deps_ok,
        "is_downloading": current_download_state["is_active"],
        "current_query": current_download_state["current_query"],
        "last_event": current_download_state["last_event"],
        "music_dir": str(DEFAULT_OUTPUT_DIR),
        "ffmpeg_dir": get_ffmpeg_directory(),
    }


@app.post("/api/info")
async def extract_metadata(req: InfoRequest):
    """Extrae información previa de un video/playlist sin descargarlo."""
    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="Debes proporcionar una URL o término de búsqueda.")
    
    try:
        if req.cookies:
            save_cookies_netscape(req.cookies)
        downloader = MusicDownloader()
        info = await asyncio.to_thread(downloader.extract_info, req.query)
        
        if not info:
            raise HTTPException(status_code=404, detail="No se encontró contenido para esta consulta.")

        is_playlist = "_type" in info and info["_type"] == "playlist" or "entries" in info
        entries = info.get("entries", []) if is_playlist else [info]
        entries = [e for e in entries if e]

        formatted_entries = []
        for idx, item in enumerate(entries, start=1):
            if not item or not isinstance(item, dict):
                continue
            item_id = item.get("id")
            raw_title = item.get("title")
            if not raw_title or not isinstance(raw_title, str):
                raw_title = f"Pista {idx}" if not item_id else f"Pista ({item_id})"
            
            clean_title_str = clean_song_title(raw_title)

            # Obtener o resolver miniatura
            thumb_url = item.get("thumbnail")
            if not thumb_url and item.get("thumbnails") and isinstance(item["thumbnails"], list) and len(item["thumbnails"]) > 0:
                thumb_url = item["thumbnails"][-1].get("url")
            if not thumb_url and item_id:
                thumb_url = f"https://i.ytimg.com/vi/{item_id}/hqdefault.jpg"

            formatted_entries.append({
                "index": idx,
                "title": clean_title_str,
                "raw_title": raw_title,
                "duration_seconds": item.get("duration") or 0,
                "uploader": item.get("uploader") or item.get("channel") or "YouTube",
                "thumbnail": thumb_url,
                "id": item_id,
            })

        main_thumb = info.get("thumbnail")
        if not main_thumb and formatted_entries:
            main_thumb = formatted_entries[0]["thumbnail"]

        return {
            "success": True,
            "is_playlist": is_playlist,
            "title": info.get("title") or (entries[0].get("title") if entries else "Audio"),
            "uploader": info.get("uploader") or (entries[0].get("uploader") if entries else "YouTube"),
            "thumbnail": main_thumb,
            "total_items": len(entries),
            "entries": formatted_entries,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al analizar el contenido: {str(e)}")


@app.post("/api/check-duplicates")
async def check_duplicates(req: CheckDuplicatesRequest):
    """
    Verifica si los títulos de canciones ya existen en cualquier parte de la carpeta Musica/.
    Retorna la lista de canciones duplicadas y sus rutas relativas.
    """
    if not DEFAULT_OUTPUT_DIR.exists() or not req.titles:
        return {"duplicates": []}

    # Escanear archivos existentes
    existing_files: Dict[str, str] = {}
    for root, dirs, files in os.walk(DEFAULT_OUTPUT_DIR):
        for file in files:
            if file.lower().endswith((".mp3", ".m4a", ".flac", ".wav", ".opus")):
                stem = Path(file).stem.lower().strip()
                rel_path = str((Path(root) / file).relative_to(DEFAULT_OUTPUT_DIR))
                existing_files[stem] = rel_path

    duplicates = []
    for title in req.titles:
        clean_name = clean_song_title(title).lower().strip()
        raw_name = title.lower().strip()
        
        # Comprobar coincidencia exacta o limpia
        matched_path = existing_files.get(clean_name) or existing_files.get(raw_name)
        if matched_path:
            duplicates.append({
                "title": title,
                "clean_title": clean_song_title(title),
                "existing_path": matched_path,
            })

    return {"duplicates": duplicates, "has_duplicates": len(duplicates) > 0}


@app.post("/api/sync-cookies")
async def sync_cookies(req: SyncCookiesRequest):
    """Recibe cookies de sesión desde la extensión para omitir restricciones de edad."""
    path = save_cookies_netscape(req.cookies)
    return {"success": path is not None, "total_cookies": len(req.cookies)}


@app.post("/api/download")
async def start_download(req: DownloadRequest, background_tasks: BackgroundTasks):
    """Inicia la descarga de música en segundo plano."""
    if current_download_state["is_active"]:
        return JSONResponse(
            status_code=409,
            content={"success": False, "message": "Ya hay una descarga en progreso. Por favor espera."}
        )

    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="Se requiere una URL o término de búsqueda.")

    current_download_state["is_active"] = True
    current_download_state["current_query"] = req.query
    current_download_state["cancel_requested"] = False
    current_download_state["last_event"] = {
        "status": "analizando",
        "song_title": req.query,
        "percent": 0.0,
        "overall_percent": 0.0,
    }

    background_tasks.add_task(run_download_task, req)
    return {"success": True, "message": "Descarga iniciada exitosamente."}


@app.api_route("/api/shutdown", methods=["GET", "POST", "OPTIONS"])
async def shutdown_server(request: Request):
    """
    Detiene descargas activas, elimina archivos parciales y apaga el proceso del servidor de forma limpia.
    """
    # 1. Marcar cancelación si hay descarga
    current_download_state["cancel_requested"] = True
    current_download_state["is_active"] = False

    # 2. Limpiar archivos corruptos o parciales
    clean_partial_files()

    # 3. Emitir evento de apagado a clientes conectados
    shutdown_payload = {
        "status": "apagado",
        "song_title": "Servidor detenido correctamente.",
    }
    if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
        try:
            asyncio.run_coroutine_threadsafe(broadcast_event(shutdown_payload), MAIN_EVENT_LOOP)
        except Exception:
            pass

    # 4. Programar cierre del proceso en 0.5s
    def _kill():
        import time
        time.sleep(0.5)
        print("\n[CrisDescarga] Servidor detenido de forma segura.")
        os._exit(0)

    threading.Thread(target=_kill, daemon=True).start()

    return {
        "success": True,
        "message": "El servidor se ha detenido y los archivos temporales han sido limpiados.",
    }


@app.get("/api/progress/stream")
async def stream_progress(request: Request):
    """Canal Server-Sent Events (SSE) para enviar actualizaciones en tiempo real."""
    async def event_generator():
        queue = asyncio.Queue()
        progress_subscribers.append(queue)
        
        if current_download_state["last_event"]:
            yield f"data: {json.dumps(current_download_state['last_event'])}\n\n"
            
        try:
            while True:
                if await request.is_disconnected():
                    break
                
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(data)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            if queue in progress_subscribers:
                progress_subscribers.remove(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@app.get("/api/library")
async def get_downloaded_library():
    """Devuelve la lista de canciones y carpetas descargadas en la carpeta Musica/."""
    library_items = []
    
    if not DEFAULT_OUTPUT_DIR.exists():
        return {"items": [], "total_size_mb": 0, "path": str(DEFAULT_OUTPUT_DIR)}

    total_bytes = 0
    for root, dirs, files in os.walk(DEFAULT_OUTPUT_DIR):
        rel_dir = Path(root).relative_to(DEFAULT_OUTPUT_DIR)
        folder_name = "Carpeta Raíz" if str(rel_dir) == "." else str(rel_dir)
        
        for file in files:
            if file.lower().endswith((".mp3", ".m4a", ".flac", ".wav", ".opus")):
                file_path = Path(root) / file
                size = file_path.stat().st_size
                total_bytes += size
                library_items.append({
                    "name": file,
                    "folder": folder_name,
                    "size_mb": round(size / (1024 * 1024), 2),
                    "modified": file_path.stat().st_mtime,
                    "ext": file_path.suffix.replace(".", "").upper(),
                })

    library_items.sort(key=lambda x: x["modified"], reverse=True)

    return {
        "items": library_items,
        "total_files": len(library_items),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "path": str(DEFAULT_OUTPUT_DIR),
    }


@app.post("/api/open-folder")
async def open_target_folder(req: OpenFolderRequest):
    """Abre la carpeta de música o una subcarpeta en el explorador de archivos."""
    target_path = DEFAULT_OUTPUT_DIR
    if req.subfolder and req.subfolder not in ["Carpeta Raíz", "Raíz"]:
        target_path = DEFAULT_OUTPUT_DIR / req.subfolder

    target_path.mkdir(parents=True, exist_ok=True)

    try:
        if sys.platform == "win32":
            os.startfile(str(target_path))
        elif sys.platform == "darwin":
            os.system(f'open "{target_path}"')
        else:
            os.system(f'xdg-open "{target_path}"')
        return {"success": True, "opened": str(target_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"No se pudo abrir la carpeta: {str(e)}")


# Montar archivos estáticos para la interfaz web
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


# ============================================================================
# Helpers de Puerto y Ejecución Principal
# ============================================================================

def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    """Comprueba si un puerto TCP ya está en uso."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0


def find_available_port(start_port: int = 8000, max_attempts: int = 10, host: str = "127.0.0.1") -> int:
    """Busca el primer puerto disponible a partir de start_port."""
    for port in range(start_port, start_port + max_attempts):
        if not is_port_in_use(port, host):
            return port
    return start_port


def find_brave_browser() -> Optional[str]:
    """Busca la ruta del ejecutable de Brave Browser en el sistema (Windows, macOS, Linux)."""
    candidates = []

    if sys.platform == "win32":
        candidates.extend([
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
            r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.expandvars(r"%APPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.expandvars(r"%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        ])
    elif sys.platform == "darwin":
        # macOS
        candidates.extend([
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            os.path.expanduser("~/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
        ])
    else:
        # Linux / BSD
        candidates.extend([
            "/usr/bin/brave-browser",
            "/usr/bin/brave",
            "/snap/bin/brave",
            "/usr/local/bin/brave-browser",
        ])

    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK if sys.platform != "win32" else os.R_OK):
            return c

    which_brave = shutil.which("brave-browser") or shutil.which("brave") or shutil.which("brave.exe")
    if which_brave and os.path.isfile(which_brave):
        return which_brave

    return None


def start_server(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True):
    """Inicia el servidor local buscando puerto libre y abre el navegador."""
    selected_port = find_available_port(port, host=host)

    print_youtube_banner(
        title="CRISDESCARGA STUDIO",
        subtitle="● EN EJECUCIÓN",
        host=host,
        port=selected_port,
        music_dir=DEFAULT_OUTPUT_DIR,
    )
    check_and_ensure_dependencies()

    if open_browser:
        def _open():
            import time
            time.sleep(1.0)
            app_url = f"http://{host}:{selected_port}"
            ext_dir = (Path(__file__).resolve().parent / "extension").resolve()
            
            opened = False
            brave_path = find_brave_browser()

            if brave_path:
                try:
                    temp_profile = Path(tempfile.gettempdir()) / "CrisDescargaBraveProfile"
                    temp_profile.mkdir(parents=True, exist_ok=True)
                    cmd = [
                        brave_path,
                        f"--user-data-dir={str(temp_profile)}",
                    ]
                    if ext_dir.exists():
                        cmd.append(f"--load-extension={str(ext_dir)}")
                    cmd.extend([
                        "--no-first-run",
                        "--no-default-browser-check",
                        app_url,
                    ])
                    subprocess.Popen(cmd)
                    opened = True
                except Exception:
                    opened = False

            # Si el equipo no tiene Brave instalado o falló el lanzamiento, abrir con el navegador predeterminado
            if not opened:
                webbrowser.open(app_url)
        
        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run(app, host=host, port=selected_port, log_level="info", access_log=False)


if __name__ == "__main__":
    start_server()
