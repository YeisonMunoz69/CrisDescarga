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
import signal
import socket
import asyncio
import threading
import webbrowser
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any

import uvicorn
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Importar el motor de descarga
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


class CheckDuplicatesRequest(BaseModel):
    titles: List[str]


class OpenFolderRequest(BaseModel):
    subfolder: Optional[str] = None


class ShutdownRequest(BaseModel):
    force: bool = False


# ============================================================================
# Helpers de Eventos, Limpieza y Streaming
# ============================================================================

def clean_partial_files():
    """Busca y elimina archivos parciales o temporales (.part, .ytdl, .temp) en la carpeta Musica."""
    if not DEFAULT_OUTPUT_DIR.exists():
        return
    
    patterns = ["**/*.part", "**/*.ytdl", "**/*.temp", "**/*.tmp", "**/*.webp"]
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


def progress_event_bridge(event: ProgressEvent):
    """Puente seguro entre el callback de MusicDownloader y el loop async principal."""
    global MAIN_EVENT_LOOP

    # Si se solicitó cancelar, emitir estado
    if current_download_state["cancel_requested"]:
        return

    status_es = event.status
    if event.status == "extracting":
        status_es = "analizando"
    elif event.status == "starting":
        status_es = "iniciando"
    elif event.status == "downloading":
        status_es = "descargando"
    elif event.status == "converting":
        status_es = "procesando"
    elif event.status == "finished":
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
    }
    
    if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
        try:
            asyncio.run_coroutine_threadsafe(broadcast_event(event_payload), MAIN_EVENT_LOOP)
        except Exception as e:
            print(f"[Error emitiendo evento SSE]: {e}", file=sys.stderr)


def run_download_task(request: DownloadRequest):
    """Ejecuta el proceso de descarga en segundo plano con soporte para filtrado de playlists."""
    global MAIN_EVENT_LOOP
    current_download_state["is_active"] = True
    current_download_state["current_query"] = request.query
    current_download_state["cancel_requested"] = False

    try:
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
        
        # Si se especificaron índices para la playlist, extraer info primero y descargar solo las elegidas
        if request.selected_indices and len(request.selected_indices) > 0:
            info = downloader.extract_info(request.query)
            is_playlist = "_type" in info and info["_type"] == "playlist" or "entries" in info
            
            if is_playlist and "entries" in info:
                entries = [e for e in info.get("entries", []) if e]
                selected_set = set(request.selected_indices)
                target_dir = config.resolve_output_path(info.get("title") or "Playlist")
                ydl_opts = downloader._build_ydl_options(target_dir)
                
                import yt_dlp
                downloaded_items = []
                failed_items = []
                total_selected = len(selected_set)
                current_selected_count = 0
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    for idx, entry in enumerate(entries, start=1):
                        if current_download_state["cancel_requested"]:
                            break
                        if idx not in selected_set:
                            continue
                        
                        current_selected_count += 1
                        downloader.current_item_index = current_selected_count
                        downloader.total_playlist_items = total_selected
                        downloader.current_playlist_title = info.get("title") or "Playlist"
                        raw_title = entry.get("title", f"Pista {idx}")
                        downloader.current_song_title = clean_song_title(raw_title) if request.clean_titles else raw_title
                        
                        progress_event_bridge(ProgressEvent(
                            status="starting",
                            song_title=downloader.current_song_title,
                            current_item=current_selected_count,
                            total_items=total_selected,
                            playlist_title=downloader.current_playlist_title,
                        ))
                        
                        entry_url = entry.get("webpage_url") or entry.get("url") or (f"https://www.youtube.com/watch?v={entry.get('id')}" if entry.get('id') else request.query)
                        try:
                            ret = ydl.download([entry_url])
                            if ret == 0:
                                downloaded_items.append(downloader.current_song_title)
                            else:
                                failed_items.append(downloader.current_song_title)
                        except Exception:
                            failed_items.append(downloader.current_song_title)

                result = {
                    "success": len(downloaded_items) > 0,
                    "target_dir": str(target_dir),
                    "playlist_title": downloader.current_playlist_title,
                    "total_items": total_selected,
                    "downloaded": downloaded_items,
                    "failed": failed_items,
                }
            else:
                result = downloader.download(request.query)
        else:
            result = downloader.download(request.query)

        final_payload = {
            "status": "completado" if result.get("success") else "error",
            "result": result,
            "song_title": "Descarga completada con éxito" if result.get("success") else "Hubo inconvenientes en la descarga",
            "percent": 100.0,
            "percent_str": "100%",
        }
        
        if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
            asyncio.run_coroutine_threadsafe(broadcast_event(final_payload), MAIN_EVENT_LOOP)

    except Exception as ex:
        clean_partial_files()
        error_payload = {
            "status": "error",
            "error_message": str(ex),
            "song_title": "Error en el proceso de descarga",
        }
        if MAIN_EVENT_LOOP and MAIN_EVENT_LOOP.is_running():
            asyncio.run_coroutine_threadsafe(broadcast_event(error_payload), MAIN_EVENT_LOOP)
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
        "music_dir": str(DEFAULT_OUTPUT_DIR),
        "ffmpeg_dir": get_ffmpeg_directory(),
    }


@app.post("/api/info")
async def extract_metadata(req: InfoRequest):
    """Extrae información previa de un video/playlist sin descargarlo."""
    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="Debes proporcionar una URL o término de búsqueda.")
    
    try:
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


def start_server(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True):
    """Inicia el servidor local buscando puerto libre y abre el navegador."""
    selected_port = find_available_port(port, host=host)

    print("=" * 65)
    print("CRISDESCARGA — SERVIDOR WEB LOCAL")
    print(f"Servidor activo en: http://{host}:{selected_port}")
    print(f"Carpeta de música: {DEFAULT_OUTPUT_DIR}")
    print("=" * 65)

    if open_browser:
        def _open():
            import time
            time.sleep(1.0)
            app_url = f"http://{host}:{selected_port}"
            ext_dir = (Path(__file__).resolve().parent / "extension").resolve()
            
            opened = False
            if sys.platform == "win32" and ext_dir.exists():
                browsers = [
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                    r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
                ]
                
                # Perfil temporal aislado para forzar que Chromium cargue la extensión sin conflicto con ventanas abiertas
                temp_profile = Path(os.environ.get("TEMP", "C:/Temp")) / "CrisDescargaSessionProfile"
                temp_profile.mkdir(parents=True, exist_ok=True)

                for b_path in browsers:
                    if os.path.exists(b_path):
                        try:
                            cmd = [
                                b_path,
                                f"--user-data-dir={str(temp_profile)}",
                                f"--load-extension={str(ext_dir)}",
                                "--no-first-run",
                                "--no-default-browser-check",
                                app_url
                            ]
                            subprocess.Popen(cmd)
                            opened = True
                            break
                        except Exception:
                            pass
            if not opened:
                webbrowser.open(app_url)
        
        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run(app, host=host, port=selected_port, log_level="info")


if __name__ == "__main__":
    start_server()
