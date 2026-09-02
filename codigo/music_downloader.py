#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎵 Descargador de Música de Alta Calidad (YouTube / yt-dlp)
==========================================================
Motor modular y robusto de descarga de música con soporte para videos individuales,
playlists completas, búsqueda directa, múltiples formatos (MP3, M4A, FLAC, WAV, OPUS)
y organización flexible de carpetas.

Preparado tanto para uso en CLI / Interactivo como para integración con interfaces
gráficas y APIs web locales.
"""

from __future__ import annotations

import os
import sys
import re
import shutil
import argparse
from enum import Enum
from pathlib import Path
from dataclasses import dataclass
from typing import Callable, Optional, Dict, Any, List

# Configuración de encoding para consola Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass


# Si está dentro de la carpeta codigo/, guardar en la raíz del proyecto
_current_dir = Path(__file__).resolve().parent
if _current_dir.name in ["codigo", "src"]:
    DEFAULT_OUTPUT_DIR = _current_dir.parent / "Musica"
else:
    DEFAULT_OUTPUT_DIR = _current_dir / "Musica"

class AudioFormat(str, Enum):
    MP3 = "mp3"
    M4A = "m4a"
    FLAC = "flac"
    WAV = "wav"
    OPUS = "opus"

class AudioQuality(str, Enum):
    Q320 = "320"
    Q256 = "256"
    Q192 = "192"
    Q128 = "128"
    BEST = "best"

class PlaylistFolderMode(str, Enum):
    AUTO_PLAYLIST_NAME = "auto"    # Crear subcarpeta con el nombre de la playlist
    ROOT = "root"                  # Guardar directamente en la carpeta raíz de Música
    CUSTOM = "custom"              # Guardar en una subcarpeta personalizada


# ============================================================================
# Clases de Datos
# ============================================================================

@dataclass
class DownloadConfig:
    """Configuración para el proceso de descarga."""
    output_dir: Path = DEFAULT_OUTPUT_DIR
    audio_format: AudioFormat = AudioFormat.MP3
    audio_quality: AudioQuality = AudioQuality.Q320
    embed_thumbnail: bool = True
    embed_metadata: bool = True
    embed_lyrics: bool = True
    clean_filenames: bool = True
    playlist_folder_mode: PlaylistFolderMode = PlaylistFolderMode.AUTO_PLAYLIST_NAME
    custom_subfolder: Optional[str] = None
    max_retries: int = 10
    sleep_interval: int = 1

    def resolve_output_path(self, playlist_title: Optional[str] = None) -> Path:
        """Calcula el directorio final donde se guardarán las canciones."""
        base_dir = Path(self.output_dir)
        
        if playlist_title and self.playlist_folder_mode == PlaylistFolderMode.AUTO_PLAYLIST_NAME:
            safe_folder = sanitize_filename(playlist_title)
            return base_dir / safe_folder
        elif self.playlist_folder_mode == PlaylistFolderMode.CUSTOM and self.custom_subfolder:
            safe_folder = sanitize_filename(self.custom_subfolder)
            return base_dir / safe_folder
        
        return base_dir


@dataclass
class ProgressEvent:
    """Evento de progreso emitido durante la descarga."""
    status: str  # 'extracting', 'starting', 'downloading', 'converting', 'finished', 'error'
    song_title: str = ""
    percent: float = 0.0
    percent_str: str = "0.0%"
    speed_str: str = ""
    eta_str: str = ""
    downloaded_bytes: int = 0
    total_bytes: int = 0
    current_item: int = 1
    total_items: int = 1
    playlist_title: Optional[str] = None
    error_message: Optional[str] = None
    file_path: Optional[str] = None


# ============================================================================
# Utilidades
# ============================================================================

def sanitize_filename(name: Optional[str]) -> str:
    """Elimina caracteres inválidos para nombres de archivo en Windows y otros OS."""
    if not name or not isinstance(name, str):
        return "audio"
    cleaned = re.sub(r'[\\/*?:"<>|]', "", str(name))
    cleaned = re.sub(r'\s+', " ", cleaned).strip()
    return cleaned or "audio"


def clean_song_title(title: Optional[str]) -> str:
    """
    Limpia el título de un video de YouTube eliminando etiquetas comunes
    (e.g., '(Official Video)', '[Lyric Video]', '4K 60FPS', etc.)
    """
    if not title or not isinstance(title, str):
        return str(title) if title is not None else "Audio"
        
    patterns = [
        r'\s*[\(\[\{](?:official\s+(?:music\s+)?video|video\s+oficial)[\)\]\}]',
        r'\s*[\(\[\{](?:official\s+audio|audio\s+oficial)[\)\]\}]',
        r'\s*[\(\[\{](?:official\s+lyric\s+video|lyric\s+video|lyrics|letra)[\)\]\}]',
        r'\s*[\(\[\{](?:visualizer|audio|remastered|remaster|hd|4k|hq|4k\s+60fps)[\)\]\}]',
        r'\s*[\(\[\{](?:videoclip|clip\s+oficial|extended\s+version|full\s+album)[\)\]\}]',
        r'\s*[\(\[\{](?:prod\.\s+by\s+[^)\]}]+)[\)\]\}]',
        r'^\s*[\(\[\{]HQ[\)\]\}]\s*',
        r'\|\s*Official\s+Music\s+Video',
        r'\|\s*Video\s+Oficial',
    ]
    cleaned = str(title)
    for pattern in patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    
    cleaned = re.sub(r'\s+', " ", cleaned).strip()
    return cleaned if cleaned else title


def get_ffmpeg_directory() -> Optional[str]:
    """Busca y retorna el directorio que contiene ffmpeg.exe y ffprobe.exe."""
    # 1. Comprobar si ya está en PATH
    found = shutil.which("ffmpeg")
    if found:
        return str(Path(found).parent)

    # 2. Comprobar rutas portables relativas al proyecto USB
    portable_paths = [
        _current_dir / "bin",
        _current_dir.parent / "bin",
        _current_dir / "ffmpeg" / "bin",
        _current_dir.parent / "ffmpeg" / "bin",
        _current_dir / "ffmpeg",
        _current_dir.parent / "ffmpeg",
    ]
    for p in portable_paths:
        if (p / "ffmpeg.exe").exists():
            return str(p)

    # 3. Rutas conocidas en Windows (WinGet Packages, Links, Program Files)
    if sys.platform == "win32":
        possible_roots = [
            Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
            Path(os.environ.get("PROGRAMFILES", "")),
            Path(os.environ.get("USERPROFILE", "")) / "AppData" / "Local" / "ffmpeg" / "bin",
        ]
        for root in possible_roots:
            if root.exists():
                try:
                    for match in root.glob("**/ffmpeg.exe"):
                        return str(match.parent)
                except Exception:
                    pass
    return None


def check_and_ensure_dependencies() -> bool:
    """Verifica si yt_dlp, ffmpeg y mutagen están disponibles en el entorno."""
    # Añadir rutas de Scripts de Python y WinGet al PATH en Windows si no están
    if sys.platform == "win32":
        extra_paths = [
            Path(os.environ.get("APPDATA", "")) / "Python" / f"Python{sys.version_info.major}{sys.version_info.minor}" / "Scripts",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
            Path(os.environ.get("PROGRAMFILES", "")) / "ffmpeg" / "bin",
            Path(os.environ.get("USERPROFILE", "")) / "AppData" / "Local" / "ffmpeg" / "bin",
        ]
        for p in extra_paths:
            if p.exists() and str(p) not in os.environ.get("PATH", ""):
                os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")

    # Verificar si yt_dlp se puede importar
    try:
        import yt_dlp
    except ImportError:
        print("❌ Error: La librería 'yt-dlp' no está instalada en el entorno de Python.")
        print("   Instálala con: pip install yt-dlp")
        return False

    # Verificar mutagen para carátulas y metadatos avanzados
    try:
        import mutagen
    except ImportError:
        print("⚠️ Advertencia: 'mutagen' no está instalado. Es recomendado para incrustar carátulas.")
        print("   Instálalo con: pip install mutagen")

    # Verificar si ffmpeg está en el PATH o en ubicaciones conocidas
    ffmpeg_dir = get_ffmpeg_directory()
    if ffmpeg_dir:
        if ffmpeg_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
        return True

    print("⚠️ Advertencia: 'ffmpeg' no se encontró en el PATH del sistema.")
    print("   La conversión y etiquetado de audio requieren FFmpeg.")
    print("   Instálalo con: winget install Gyan.FFmpeg.Essentials")
    return False


# ============================================================================
# Motor de Descargas (MusicDownloader)
# ============================================================================


def resolve_clean_audio_alternative(url_or_query: str) -> Optional[Dict[str, Any]]:
    """
    Si un video o cancion de YouTube tiene restriccion de edad (Sign in to confirm your age),
    obtiene el titulo mediante la API publica oEmbed de YouTube y busca automaticamente
    la pista de audio oficial / Topic release que no tiene restricciones.
    """
    import urllib.request
    import json
    import yt_dlp

    title = None
    if "youtube.com" in url_or_query or "youtu.be" in url_or_query:
        try:
            oembed_url = f"https://www.youtube.com/oembed?url={url_or_query}&format=json"
            req = urllib.request.Request(oembed_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                title = data.get("title")
        except Exception:
            pass

    if not title:
        title = url_or_query.replace("https://music.youtube.com/watch?v=", "").replace("https://www.youtube.com/watch?v=", "")

    search_query = f"ytsearch5:{title} audio"
    ydl_opts = {
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
    }
    ffmpeg_dir = get_ffmpeg_directory()
    if ffmpeg_dir:
        ydl_opts["ffmpeg_location"] = ffmpeg_dir

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            search_res = ydl.extract_info(search_query, download=False)
            entries = search_res.get("entries", []) if search_res else []
            for entry in entries:
                vid = entry.get("id")
                if not vid:
                    continue
                try:
                    test_opts = {
                        "format": "bestaudio/best",
                        "skip_download": True,
                        "quiet": True,
                        "no_warnings": True,
                    }
                    if ffmpeg_dir:
                        test_opts["ffmpeg_location"] = ffmpeg_dir
                    with yt_dlp.YoutubeDL(test_opts) as test_ydl:
                        track_info = test_ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
                        if track_info and (track_info.get("formats") or track_info.get("url")):
                            return track_info
                except Exception:
                    continue
    except Exception:
        pass
    return None



def search_lyrics_smart(full_title: str, artist: Optional[str] = None) -> Optional[str]:
    """
    Busca la letra de una canción en LRCLIB utilizando el título y artista limpios.
    Soporta letras en español, inglés y otros idiomas con respuesta instantánea (~150ms).
    """
    import urllib.request
    import urllib.parse
    import json
    import re

    # Limpiar sufijos típicos de YouTube como (Official Video), [4K], etc.
    clean = re.sub(r'\s*[\(\[\{](?:official|audio|video|lyrics|hd|4k|remastered|video musical|en vivo|live|letra|cover)[^\)\]\}]*[\)\]\}]', '', full_title, flags=re.IGNORECASE).strip()
    
    artist_candidate = artist
    track_candidate = clean
    parts = clean.split(' - ', 1)
    if len(parts) == 2 and not artist:
        artist_candidate, track_candidate = parts[0].strip(), parts[1].strip()

    # 1. Búsqueda directa exacta si se identificó artista y título
    if artist_candidate and track_candidate:
        try:
            q = urllib.parse.urlencode({'track_name': track_candidate, 'artist_name': artist_candidate})
            req = urllib.request.Request(f'https://lrclib.net/api/get?{q}', headers={'User-Agent': 'CrisDescarga/2.1'})
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                if data and isinstance(data, dict):
                    lyr = data.get('plainLyrics') or data.get('syncedLyrics')
                    if lyr:
                        return lyr
        except Exception:
            pass

    # 2. Búsqueda por consulta difusa si la búsqueda directa no arrojó resultados
    try:
        q = urllib.parse.urlencode({'q': clean})
        req = urllib.request.Request(f'https://lrclib.net/api/search?{q}', headers={'User-Agent': 'CrisDescarga/2.1'})
        with urllib.request.urlopen(req, timeout=3.5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            if data and isinstance(data, list) and len(data) > 0:
                for item in data:
                    lyr = item.get('plainLyrics') or item.get('syncedLyrics')
                    if lyr:
                        return lyr
    except Exception:
        pass

    return None


def fetch_and_embed_lyrics(file_path: Path, title: str, artist: Optional[str] = None) -> bool:
    """
    Incrusta la letra directamente dentro del archivo de audio (.mp3, .m4a, .flac)
    utilizando etiquetas ID3/MP4 estándar (USLT / ©lyr / LYRICS).
    """
    if not file_path.exists():
        return False
    
    ext = file_path.suffix.lower()
    if ext not in [".mp3", ".m4a", ".flac", ".ogg"]:
        return False

    lyrics_text = search_lyrics_smart(title, artist)
    if not lyrics_text:
        return False

    try:
        if ext == ".mp3":
            from mutagen.id3 import ID3, USLT, Encoding
            try:
                audio = ID3(str(file_path))
            except Exception:
                audio = ID3()
            audio.delall("USLT")
            audio.add(USLT(encoding=Encoding.UTF8, lang="eng", desc="Lyrics", text=lyrics_text))
            audio.save(str(file_path), v2_version=3)
            return True
        elif ext == ".m4a":
            from mutagen.mp4 import MP4
            audio = MP4(str(file_path))
            audio["\xa9lyr"] = [lyrics_text]
            audio.save()
            return True
        elif ext == ".flac":
            from mutagen.flac import FLAC
            audio = FLAC(str(file_path))
            audio["LYRICS"] = [lyrics_text]
            audio.save()
            return True
    except Exception as e:
        print(f"[Letras]: No se pudo incrustar letra en {file_path.name}: {e}", file=sys.stderr)
    return False


class MusicDownloader:
    """
    Motor principal de descargas musicales basado en la API nativa de yt-dlp.
    """

    def __init__(
        self,
        config: Optional[DownloadConfig] = None,
        progress_callback: Optional[Callable[[ProgressEvent], None]] = None,
    ):
        self.config = config or DownloadConfig()
        self.progress_callback = progress_callback
        self.current_playlist_title: Optional[str] = None
        self.current_item_index: int = 1
        self.total_playlist_items: int = 1
        self.current_song_title: str = ""

    def _emit_event(self, event: ProgressEvent):
        """Emite un evento de progreso al callback configurado si existe."""
        if self.progress_callback:
            try:
                self.progress_callback(event)
            except Exception as e:
                print(f"[Callback Error]: {e}", file=sys.stderr)

    def extract_info(self, url_or_search: str) -> Dict[str, Any]:
        """
        Extrae información y metadatos de un video, búsqueda o playlist
        sin descargar los archivos.
        """
        import yt_dlp

        query = url_or_search.strip()
        if not (query.startswith("http://") or query.startswith("https://")):
            query = f"ytsearch1:{query}"

        ydl_opts = {
            "extract_flat": "in_playlist",
            "skip_download": True,
            "quiet": True,
            "no_warnings": True,
            "extractor_args": {
                "youtube": {
                    "player_client": ["android", "web", "mweb", "ios"],
                }
            },
        }

        # Comprobar si existe cookies.txt para saltar restricciones de edad
        cookie_candidates = [
            _current_dir / "cookies.txt",
            _current_dir.parent / "cookies.txt",
            Path.cwd() / "cookies.txt",
        ]
        for c_file in cookie_candidates:
            if c_file.is_file() and c_file.stat().st_size > 50:
                ydl_opts["cookiefile"] = str(c_file.resolve())
                break

        ffmpeg_dir = get_ffmpeg_directory()
        if ffmpeg_dir:
            ydl_opts["ffmpeg_location"] = ffmpeg_dir

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(query, download=False)
            except Exception as e:
                err_str = str(e)
                if "Sign in to confirm your age" in err_str or "inappropriate for some users" in err_str:
                    alt_info = resolve_clean_audio_alternative(query)
                    if alt_info:
                        return alt_info
                raise e
            if not info:
                return {}

            # Si es búsqueda individual o video y no trajo miniatura directa, resolverla
            if "entries" in info and info.get("entries"):
                for entry in info["entries"]:
                    if entry and not entry.get("thumbnail") and entry.get("id"):
                        entry["thumbnail"] = f"https://i.ytimg.com/vi/{entry['id']}/hqdefault.jpg"
            elif not info.get("thumbnail") and info.get("id"):
                info["thumbnail"] = f"https://i.ytimg.com/vi/{info['id']}/hqdefault.jpg"

            return info

    def _on_yt_progress(self, d: Dict[str, Any]):
        """Hook interno de progreso de yt-dlp."""
        status = d.get("status")

        if status == "downloading":
            total_bytes = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes") or 0
            
            percent = (downloaded / total_bytes * 100) if total_bytes > 0 else 0.0
            
            raw_percent_str = d.get("_percent_str", f"{percent:.1f}%")
            clean_percent_str = re.sub(r'\x1b\[[0-9;]*m', '', raw_percent_str).strip()
            
            speed_str = re.sub(r'\x1b\[[0-9;]*m', '', d.get("_speed_str", "N/A")).strip()
            eta_str = re.sub(r'\x1b\[[0-9;]*m', '', d.get("_eta_str", "N/A")).strip()

            event = ProgressEvent(
                status="downloading",
                song_title=self.current_song_title,
                percent=percent,
                percent_str=clean_percent_str,
                speed_str=speed_str,
                eta_str=eta_str,
                downloaded_bytes=downloaded,
                total_bytes=total_bytes,
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
            )
            self._emit_event(event)

        elif status == "finished":
            event = ProgressEvent(
                status="converting",
                song_title=self.current_song_title,
                percent=100.0,
                percent_str="100%",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
                file_path=d.get("filename"),
            )
            self._emit_event(event)

    def _build_ydl_options(self, target_dir: Path) -> Dict[str, Any]:
        """Construye las opciones de configuración para YoutubeDL."""
        target_dir.mkdir(parents=True, exist_ok=True)
        
        output_template = str(target_dir / "%(title)s.%(ext)s")

        postprocessors = []

        # 1. Extracción y conversión de audio
        is_lossless = self.config.audio_format in [AudioFormat.FLAC, AudioFormat.WAV]
        audio_codec = self.config.audio_format.value
        
        extract_audio_pp = {
            "key": "FFmpegExtractAudio",
            "preferredcodec": audio_codec,
        }
        if not is_lossless and self.config.audio_quality != AudioQuality.BEST:
            extract_audio_pp["preferredquality"] = self.config.audio_quality.value

        postprocessors.append(extract_audio_pp)

        # 2. Metadatos
        if self.config.embed_metadata:
            postprocessors.append({
                "key": "FFmpegMetadata",
                "add_metadata": True,
            })

        # 3. Miniatura / Carátula (EmbedThumbnail maneja internamente la conversión de webp a jpg/png)
        if self.config.embed_thumbnail and self.config.audio_format in [AudioFormat.MP3, AudioFormat.M4A, AudioFormat.FLAC]:
            postprocessors.append({
                "key": "EmbedThumbnail",
                "already_have_thumbnail": False,
            })

        ydl_opts: Dict[str, Any] = {
            "format": "bestaudio/best",
            "outtmpl": output_template,
            "postprocessors": postprocessors,
            "progress_hooks": [self._on_yt_progress],
            "ignoreerrors": True,
            "nooverwrites": True,
            "restrictfilenames": False,
            "windowsfilenames": True,
            "writethumbnail": self.config.embed_thumbnail,
            "retries": self.config.max_retries,
            "fragment_retries": self.config.max_retries,
            "quiet": True,
            "no_warnings": True,
            "extractor_args": {
                "youtube": {
                    "player_client": ["android", "web", "mweb", "ios"],
                }
            },
        }

        # Comprobar si existe cookies.txt para saltar restricciones de edad
        cookie_candidates = [
            _current_dir / "cookies.txt",
            _current_dir.parent / "cookies.txt",
            Path.cwd() / "cookies.txt",
        ]
        for c_file in cookie_candidates:
            if c_file.is_file() and c_file.stat().st_size > 50:
                ydl_opts["cookiefile"] = str(c_file.resolve())
                break

        # Especificar ubicación exacta de FFmpeg para que yt-dlp nunca falle
        ffmpeg_dir = get_ffmpeg_directory()
        if ffmpeg_dir:
            ydl_opts["ffmpeg_location"] = ffmpeg_dir

        return ydl_opts

    def download(
        self,
        url_or_search: str,
        config_override: Optional[DownloadConfig] = None,
    ) -> Dict[str, Any]:
        """
        Ejecuta la descarga de un video, búsqueda o playlist completa.
        """
        import yt_dlp

        active_config = config_override or self.config
        query = url_or_search.strip()

        if not (query.startswith("http://") or query.startswith("https://")):
            query = f"ytsearch1:{query}"

        # 1. Extraer metadatos preliminares
        self._emit_event(ProgressEvent(status="extracting", song_title="Consultando información..."))
        
        try:
            info = self.extract_info(query)
        except Exception as e:
            err_str = str(e)
            alt_info = None
            if "Sign in to confirm your age" in err_str or "inappropriate for some users" in err_str:
                alt_info = resolve_clean_audio_alternative(query)
            
            if alt_info:
                info = alt_info
            else:
                err_msg = f"Error al obtener información de la URL/Búsqueda: {e}"
                self._emit_event(ProgressEvent(status="error", error_message=err_msg))
                return {"success": False, "error": err_msg, "downloaded": [], "failed": []}

        if not info:
            err_msg = "No se encontró ningún video o contenido disponible."
            self._emit_event(ProgressEvent(status="error", error_message=err_msg))
            return {"success": False, "error": err_msg, "downloaded": [], "failed": []}

        # 2. Detectar si es playlist (excluyendo búsquedas individuales de ytsearch)
        is_search = query.startswith("ytsearch") or query.startswith("ytsearch1:")
        is_playlist = ("_type" in info and info["_type"] == "playlist" or "entries" in info) and not is_search
        entries = info.get("entries", []) if is_playlist else [info]
        entries = [e for e in entries if e]
        self.total_playlist_items = len(entries) if entries else 1
        
        if is_playlist:
            self.current_playlist_title = info.get("title") or "Playlist"
        else:
            self.current_playlist_title = None

        # 3. Determinar directorio de destino
        target_dir = active_config.resolve_output_path(self.current_playlist_title)

        ydl_opts = self._build_ydl_options(target_dir)

        downloaded_items: List[str] = []
        failed_items: List[str] = []

        # 4. Iniciar la descarga con yt_dlp
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            for idx, entry in enumerate(entries, start=1):
                self.current_item_index = idx
                raw_title = entry.get("title", f"Pista {idx}")
                self.current_song_title = clean_song_title(raw_title) if active_config.clean_filenames else raw_title
                
                self._emit_event(ProgressEvent(
                    status="starting",
                    song_title=self.current_song_title,
                    current_item=self.current_item_index,
                    total_items=self.total_playlist_items,
                    playlist_title=self.current_playlist_title,
                ))

                entry_url = entry.get("webpage_url") or entry.get("url") or (f"https://www.youtube.com/watch?v={entry.get('id')}" if entry.get('id') else query)

                try:
                    ret_code = ydl.download([entry_url])
                    if ret_code == 0:
                        downloaded_items.append(self.current_song_title)
                        
                        # Incrustar letra en el archivo de audio si está habilitado
                        if active_config.embed_lyrics:
                            artist_name = entry.get("artist") or entry.get("uploader")
                            # Buscar el archivo generado en target_dir
                            for cand in target_dir.glob("*.*"):
                                if cand.is_file() and cand.suffix.lower() in [".mp3", ".m4a", ".flac"]:
                                    if self.current_song_title.lower() in cand.name.lower() or raw_title.lower() in cand.name.lower():
                                        fetch_and_embed_lyrics(cand, self.current_song_title, artist_name)
                                        break
                        self._emit_event(ProgressEvent(
                            status="finished",
                            song_title=self.current_song_title,
                            percent=100.0,
                            percent_str="100%",
                            current_item=self.current_item_index,
                            total_items=self.total_playlist_items,
                            playlist_title=self.current_playlist_title,
                        ))
                    else:
                        failed_items.append(self.current_song_title)
                except Exception as ex:
                    failed_items.append(self.current_song_title)
                    self._emit_event(ProgressEvent(
                        status="error",
                        song_title=self.current_song_title,
                        error_message=str(ex),
                        current_item=self.current_item_index,
                        total_items=self.total_playlist_items,
                    ))

        success = len(downloaded_items) > 0 or (len(failed_items) == 0 and len(entries) == 0)
        return {
            "success": success,
            "target_dir": str(target_dir),
            "playlist_title": self.current_playlist_title,
            "total_items": self.total_playlist_items,
            "downloaded": downloaded_items,
            "failed": failed_items,
        }


# ============================================================================
# Interfaz de Consola y Modo Interactivo
# ============================================================================

def console_progress_printer(event: ProgressEvent):
    """Callback para mostrar barras y estados limpios en consola."""
    if event.status == "extracting":
        print(f"\r🔍 {event.song_title}...", end="", flush=True)
    elif event.status == "starting":
        prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
        print(f"\n🎵 {prefix}Iniciando: {event.song_title}")
    elif event.status == "downloading":
        bar_length = 25
        filled = int(bar_length * (event.percent / 100.0))
        bar = "█" * filled + "░" * (bar_length - filled)
        sys.stdout.write(
            f"\r   [{bar}] {event.percent_str:>6} | Vel: {event.speed_str:<9} | ETA: {event.eta_str:<6}"
        )
        sys.stdout.flush()
    elif event.status == "converting":
        print(f"\n   ⚙️ Procesando audio, metadatos y carátula...")
    elif event.status == "finished":
        print(f"   ✅ ¡Completado!")
    elif event.status == "error":
        print(f"\n   ❌ Error: {event.error_message}")


def interactive_wizard() -> None:
    """Guía interactiva paso a paso para el usuario en consola."""
    print("=" * 60)
    print("🎵  DESCARGADOR DE MÚSICA DE ALTA CALIDAD")
    print("=" * 60)

    # 1. URL o Término de búsqueda
    while True:
        target = input("\n🔗 Ingresa la URL de YouTube o el Nombre de la Canción/Artista:\n👉 ").strip()
        if target:
            break
        print("⚠️ Por favor ingresa una URL o término válido.")

    # 2. Selección de Formato
    print("\n🎧 Selecciona el formato de audio:")
    print("  [1] MP3 (Recomendado - Máxima compatibilidad)")
    print("  [2] M4A / AAC (Excelente calidad y compresión)")
    print("  [3] FLAC (Sin pérdida de calidad - Lossless)")
    print("  [4] WAV (Audio puro sin compresión)")
    print("  [5] OPUS (Formato moderno y ligero)")
    fmt_choice = input("Opción [1-5] (default: 1): ").strip()
    
    fmt_map = {
        "1": AudioFormat.MP3,
        "2": AudioFormat.M4A,
        "3": AudioFormat.FLAC,
        "4": AudioFormat.WAV,
        "5": AudioFormat.OPUS,
    }
    selected_format = fmt_map.get(fmt_choice, AudioFormat.MP3)

    # 3. Selección de Calidad (si aplica)
    selected_quality = AudioQuality.Q320
    if selected_format in [AudioFormat.MP3, AudioFormat.M4A, AudioFormat.OPUS]:
        print(f"\n🎚️ Selecciona la calidad de audio para {selected_format.value.upper()}:")
        print("  [1] 320 kbps (Máxima calidad de estudio)")
        print("  [2] 256 kbps (Muy alta calidad)")
        print("  [3] 192 kbps (Calidad estándar / CD)")
        print("  [4] 128 kbps (Ligero)")
        print("  [5] Máxima original de YouTube sin re-comprimir")
        q_choice = input("Opción [1-5] (default: 1): ").strip()
        q_map = {
            "1": AudioQuality.Q320,
            "2": AudioQuality.Q256,
            "3": AudioQuality.Q192,
            "4": AudioQuality.Q128,
            "5": AudioQuality.BEST,
        }
        selected_quality = q_map.get(q_choice, AudioQuality.Q320)

    # 4. Organización de Carpetas para Playlists
    folder_mode = PlaylistFolderMode.AUTO_PLAYLIST_NAME
    custom_subfolder = None

    print("\n📁 Organización de carpetas:")
    print("  [1] Automático (Si es playlist, crear una carpeta con su nombre)")
    print("  [2] Guardar todo directamente en la raíz de 'Musica/'")
    print("  [3] Guardar en una subcarpeta personalizada específica")
    f_choice = input("Opción [1-3] (default: 1): ").strip()

    if f_choice == "2":
        folder_mode = PlaylistFolderMode.ROOT
    elif f_choice == "3":
        folder_mode = PlaylistFolderMode.CUSTOM
        custom_subfolder = input("Nombre de la subcarpeta dentro de 'Musica/': ").strip()

    config = DownloadConfig(
        output_dir=DEFAULT_OUTPUT_DIR,
        audio_format=selected_format,
        audio_quality=selected_quality,
        embed_thumbnail=True,
        embed_metadata=True,
        clean_filenames=True,
        playlist_folder_mode=folder_mode,
        custom_subfolder=custom_subfolder,
    )

    downloader = MusicDownloader(config=config, progress_callback=console_progress_printer)
    
    print("\n" + "-" * 60)
    print(f"🚀 Iniciando proceso...")
    print(f"📂 Destino base: {DEFAULT_OUTPUT_DIR}")
    print(f"🎧 Formato: {selected_format.value.upper()} ({selected_quality.value if selected_quality != AudioQuality.BEST else 'Original'})")
    print("-" * 60)

    result = downloader.download(target)

    print("\n" + "=" * 60)
    if result["success"]:
        print(f"🎉 ¡Descarga finalizada con éxito!")
        print(f"📁 Guardado en: {result['target_dir']}")
        print(f"✅ Canciones descargadas: {len(result['downloaded'])}")
        if result["failed"]:
            print(f"⚠️ Canciones omitidas/fallidas: {len(result['failed'])}")
    else:
        print(f"❌ La descarga no se pudo completar o tuvo errores.")
    print("=" * 60)

    while True:
        again = input("\n¿Deseas descargar otra canción o playlist? (s/n): ").strip().lower()
        if again in ["s", "si", "y", "yes"]:
            interactive_wizard()
            break
        elif again in ["n", "no"]:
            print("\n👋 ¡Hasta pronto!")
            break


def main():
    """Punto de entrada principal con soporte de flags CLI y modo interactivo."""
    if not check_and_ensure_dependencies():
        sys.exit(1)

    parser = argparse.ArgumentParser(
        description="🎵 Descargador de Música de Alta Calidad con yt-dlp",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    
    parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help="URL del video/playlist de YouTube o nombre de la canción/artista",
    )
    parser.add_argument(
        "-f", "--format",
        choices=["mp3", "m4a", "flac", "wav", "opus"],
        default="mp3",
        help="Formato de audio de salida (default: mp3)",
    )
    parser.add_argument(
        "-q", "--quality",
        choices=["320", "256", "192", "128", "best"],
        default="320",
        help="Calidad de audio / bitrate (default: 320)",
    )
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Directorio de destino personalizado (default: ./Musica)",
    )
    parser.add_argument(
        "--playlist-mode",
        choices=["auto", "root", "custom"],
        default="auto",
        help="Organización de carpetas para playlists:\n"
             "  auto: Crea una subcarpeta con el nombre de la playlist\n"
             "  root: Guarda todo en la carpeta raíz\n"
             "  custom: Guarda en una subcarpeta dada por --subfolder",
    )
    parser.add_argument(
        "--subfolder",
        default=None,
        help="Nombre de subcarpeta cuando se usa --playlist-mode custom",
    )
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="Iniciar el asistente interactivo",
    )

    args = parser.parse_args()

    # Si no se pasa URL ni flag interactivo, iniciar el asistente interactivo
    if args.interactive or not args.query:
        interactive_wizard()
        return

    # Modo CLI no interactivo
    output_dir = Path(args.output).resolve() if args.output else DEFAULT_OUTPUT_DIR
    
    config = DownloadConfig(
        output_dir=output_dir,
        audio_format=AudioFormat(args.format),
        audio_quality=AudioQuality(args.quality),
        embed_thumbnail=True,
        embed_metadata=True,
        clean_filenames=True,
        playlist_folder_mode=PlaylistFolderMode(args.playlist_mode),
        custom_subfolder=args.subfolder,
    )

    downloader = MusicDownloader(config=config, progress_callback=console_progress_printer)
    
    print(f"\n🎵 Descargador de Música")
    print(f"📁 Destino base: {output_dir}")
    print(f"🎧 Formato: {args.format.upper()} @ {args.quality}kbps")
    print("-" * 50)
    
    result = downloader.download(args.query)
    
    print("\n" + "=" * 50)
    if result["success"]:
        print("✅ ¡Descarga completada!")
        print(f"📂 Guardado en: {result['target_dir']}")
        print(f"🎶 Descargadas: {len(result['downloaded'])}")
    else:
        print("⚠️ Hubo inconvenientes durante la descarga.")


if __name__ == "__main__":
    main()
