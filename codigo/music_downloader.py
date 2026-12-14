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
import time
import threading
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
    """Evento de progreso emitido durante la descarga y conversión."""
    status: str  # 'extracting', 'session_start', 'starting', 'downloading', 'stream_finished', 'converting', 'conversion_completed', 'tagging', 'tagging_completed', 'lyrics', 'finished_item', 'finished', 'error'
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
    overall_percent: float = 0.0
    audio_format: str = ""
    audio_quality: str = ""
    detail: str = ""
    file_size_mb: float = 0.0


try:
    from yt_dlp.postprocessor.common import PostProcessor
except ImportError:
    class PostProcessor:
        pass


class StepCallbackPP(PostProcessor):
    """Postprocesador personalizado para emitir eventos de inicio y fin de compresión/etiquetado."""
    def __init__(self, name: str, callback: Callable[[str, Dict[str, Any]], None]):
        super().__init__()
        self.name = name
        self.callback = callback

    def run(self, info: Dict[str, Any]):
        try:
            self.callback(self.name, info)
        except Exception:
            pass
        return [], info


def enable_windows_ansi() -> None:
    """Habilita el procesamiento de secuencias de escape ANSI en consolas Windows."""
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
        try:
            import ctypes
            k = ctypes.windll.kernel32
            h = k.GetStdHandle(-11)
            m = ctypes.c_ulong()
            if k.GetConsoleMode(h, ctypes.byref(m)):
                k.SetConsoleMode(h, m.value | 0x0004)
        except Exception:
            pass


def print_youtube_banner(
    title: str = "CRISDESCARGA STUDIO",
    subtitle: str = "● EN EJECUCIÓN",
    host: Optional[str] = None,
    port: Optional[int] = None,
    music_dir: Optional[Any] = None,
    extra_info: Optional[List[str]] = None,
) -> None:
    """
    Imprime el logotipo oficial de YouTube en arte ASCII con una interfaz
    estilo terminal Linux de alto impacto con acentos rojos y estado activo.
    """
    enable_windows_ansi()

    RED = "\033[91m"
    BOLD = "\033[1m"
    WHITE = "\033[97m"
    GRAY = "\033[90m"
    GREEN = "\033[92m"
    CYAN = "\033[96m"
    RESET = "\033[0m"

    # Logotipo YouTube ASCII en Rojo Vibrante con Botón Play en Blanco
    logo = [
        f"{RED}{BOLD} ▄███████████▄{RESET}",
        f"{RED}{BOLD} █████{WHITE}░▀{RED}{BOLD}██████{RESET}",
        f"{RED}{BOLD} █████{WHITE}░░░▀{RED}{BOLD}████{RESET}",
        f"{RED}{BOLD} █████{WHITE}░░░▄{RED}{BOLD}████{RESET}",
        f"{RED}{BOLD} █████{WHITE}░▄{RED}{BOLD}██████{RESET}",
        f"{RED}{BOLD} █████████████{RESET}",
        f"{RED} ─▀▀▀▀▀▀▀▀▀▀▀─{RESET}",
    ]

    info = [
        f"{WHITE}{BOLD}{title}{RESET} {GRAY}v2.1.0{RESET}   {GREEN}{BOLD}{subtitle}{RESET}",
        f"{RED}────────────────────────────────────────────────────────{RESET}",
    ]

    if host and port:
        info.append(f"{WHITE}{BOLD}Servidor Local:{RESET}   {CYAN}http://{host}:{port}{RESET}")
    if music_dir:
        info.append(f"{WHITE}{BOLD}Carpeta Música:{RESET}   {WHITE}{str(music_dir)}{RESET}")

    if extra_info:
        info.extend(extra_info)
    else:
        info.append(f"{WHITE}{BOLD}Motor de Audio:{RESET}   {WHITE}yt-dlp + FFmpeg Studio (320 kbps / FLAC){RESET}")
        info.append(f"{WHITE}{BOLD}Extensión Web:{RESET}    {GREEN}Integración 1-Clic Lista (Brave / Predeterminado){RESET}")
        info.append(f"{WHITE}{BOLD}Estado Sistema:{RESET}   {RED}{BOLD}[ SERVICIO ACTIVO • ESCUCHANDO PETICIONES ]{RESET}")

    while len(info) < len(logo):
        info.append("")

    border = f"{RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}"
    print(f"\n{border}")
    for l, r in zip(logo, info):
        print(f" {l}   {r}")
    print(f"{border}\n", flush=True)


class ConsoleProgressReporter:
    """
    Gestor y formateador de consola profesional para mostrar en tiempo real
    el progreso general de la descarga, la compresión de audio y la completitud.
    """
    def __init__(self):
        self.in_progress_line = False
        self.last_line_len = 0
        self.last_update_time = 0.0
        self._lock = threading.Lock()
        enable_windows_ansi()

    def _format_quality_desc(self, fmt: str, q: str) -> str:
        fmt_u = (fmt or "").upper()
        if q == "best":
            return "Calidad original sin re-comprimir"
        if fmt_u in ["FLAC", "WAV"]:
            return "Audio puro sin pérdida (Lossless)"
        return f"{q} kbps" if q else "320 kbps"

    def handle_event(self, event: ProgressEvent):
        with self._lock:
            st = event.status
            fmt_u = (event.audio_format or "MP3").upper()
            fmt_desc = self._format_quality_desc(fmt_u, event.audio_quality)

            RED = "\033[91m"
            BOLD = "\033[1m"
            WHITE = "\033[97m"
            GRAY = "\033[90m"
            GREEN = "\033[92m"
            CYAN = "\033[96m"
            RESET = "\033[0m"
            border = f"{RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{RESET}"

            if st == "extracting":
                self._end_progress_line()
                print(f"🔍 Consultando información en YouTube: {WHITE}{event.song_title}{RESET}...", flush=True)

            elif st == "session_start":
                self._end_progress_line()
                print(f"\n{border}")
                print(f" {RED}{BOLD}●{RESET} {WHITE}{BOLD}CRISDESCARGA{RESET} {GRAY}—{RESET} {RED}{BOLD}INICIANDO DESCARGA Y CONVERSIÓN{RESET}")
                print(f"{border}")
                if event.playlist_title:
                    print(f" {WHITE}{BOLD}Lista de Reproducción:{RESET} {CYAN}{event.playlist_title}{RESET}")
                    print(f" {WHITE}{BOLD}Pistas a procesar:{RESET}     {WHITE}{event.total_items} canciones{RESET}")
                else:
                    print(f" {WHITE}{BOLD}Pista / Búsqueda:{RESET}      {WHITE}{event.song_title}{RESET}")
                print(f" {WHITE}{BOLD}Formato seleccionado:{RESET}  {RED}{BOLD}{fmt_u}{RESET} {GRAY}({fmt_desc}){RESET}")
                if event.detail:
                    print(f" {WHITE}{BOLD}Carpeta de guardado:{RESET}   {GRAY}{event.detail}{RESET}")
                print(f"{border}\n", flush=True)

            elif st == "starting":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                print(f"🎵 {prefix}Iniciando: {WHITE}{event.song_title}{RESET}", flush=True)

            elif st == "downloading":
                now = time.time()
                # Throttling de ~120ms para una consola fluida y sin saltos
                if (now - self.last_update_time < 0.12) and (event.percent < 100.0):
                    return
                self.last_update_time = now

                bar_length = 22
                filled = int(bar_length * (min(event.percent, 100.0) / 100.0))
                bar = "█" * filled + "░" * (bar_length - filled)

                if event.total_items > 1:
                    line = f"   ⬇️ [{event.current_item}/{event.total_items}] [{bar}] {event.percent:5.1f}% | Vel: {event.speed_str:<8} | ETA: {event.eta_str:<5} | Global: {event.overall_percent:5.1f}%"
                else:
                    line = f"   ⬇️ [{bar}] {event.percent:5.1f}% | Vel: {event.speed_str:<8} | ETA: {event.eta_str:<5}"

                padding = max(0, self.last_line_len - len(line))
                sys.stdout.write("\r" + line + (" " * padding))
                sys.stdout.flush()
                self.last_line_len = max(self.last_line_len, len(line))
                self.in_progress_line = True

            elif st == "stream_finished":
                self._end_progress_line()
                print(f"   📦 {GRAY}Descarga de flujo finalizada al 100%. Iniciando compresión y post-procesamiento...{RESET}", flush=True)

            elif st == "converting":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                msg = event.detail or f"Comprimiendo y convirtiendo audio a {fmt_u} ({fmt_desc})..."
                print(f"   ⚙️  {prefix}{RED}{msg}{RESET}", flush=True)

            elif st == "conversion_completed":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                msg = event.detail or f"Conversión a {fmt_u} completada con éxito."
                print(f"   ✨ {prefix}{GREEN}{msg}{RESET}", flush=True)

            elif st == "tagging":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                print(f"   🖼️  {prefix}{event.detail or 'Incrustando carátula HD y metadatos...'}", flush=True)

            elif st == "tagging_completed":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                print(f"   🏷️  {prefix}Metadatos y carátula incrustados correctamente.", flush=True)

            elif st == "lyrics":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                print(f"   📝 {prefix}{event.detail or 'Incrustando letra sincronizada...'}", flush=True)

            elif st == "finished_item":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                size_str = f" ({event.file_size_mb:.1f} MB)" if event.file_size_mb > 0 else ""
                print(f"   ✅ {prefix}{GREEN}{BOLD}¡Completado!:{RESET} {event.song_title}{WHITE}{size_str}{RESET}\n", flush=True)

            elif st == "finished":
                self._end_progress_line()
                if event.total_items > 0 and event.current_item == 0:
                    print(f"   ❌ {RED}No se pudo descargar ninguna pista. Revisa los errores anteriores.{RESET}\n", flush=True)
                    return
                print(f"\n{border}")
                print(f" {GREEN}{BOLD}🎉 ¡DESCARGA Y CONVERSIÓN COMPLETADA!{RESET}")
                print(f"{border}")
                if event.detail:
                    print(f" {WHITE}{BOLD}Guardado en:{RESET}   {GRAY}{event.detail}{RESET}")
                print(f" {WHITE}{BOLD}Formato final:{RESET} {RED}{BOLD}{fmt_u}{RESET} {GRAY}({fmt_desc}){RESET}")
                print(f"{border}\n", flush=True)

            elif st == "error":
                self._end_progress_line()
                prefix = f"[{event.current_item}/{event.total_items}] " if event.total_items > 1 else ""
                print(f"   ❌ {prefix}{RED}Error: {event.error_message}{RESET}\n", flush=True)

    def _end_progress_line(self):
        if self.in_progress_line:
            sys.stdout.write("\n")
            sys.stdout.flush()
            self.in_progress_line = False
            self.last_line_len = 0


console_reporter = ConsoleProgressReporter()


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
    """Busca y retorna el directorio que contiene el ejecutable de ffmpeg."""
    # 1. Comprobar si ya está en PATH
    found = shutil.which("ffmpeg")
    if found:
        return str(Path(found).parent)

    # 2. Comprobar rutas portables relativas al proyecto USB
    binary_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    portable_paths = [
        _current_dir / "bin",
        _current_dir.parent / "bin",
        _current_dir / "ffmpeg" / "bin",
        _current_dir.parent / "ffmpeg" / "bin",
        _current_dir / "ffmpeg",
        _current_dir.parent / "ffmpeg",
    ]
    for p in portable_paths:
        if (p / binary_name).exists():
            return str(p)

    # 3. macOS: Rutas de Homebrew (Apple Silicon / Intel) y MacPorts
    if sys.platform == "darwin":
        mac_paths = [
            Path("/opt/homebrew/bin"),
            Path("/usr/local/bin"),
            Path("/opt/local/bin"),
            Path(os.path.expanduser("~/homebrew/bin")),
        ]
        for p in mac_paths:
            if (p / "ffmpeg").exists():
                return str(p)

    # 4. Linux: Rutas estándar del sistema
    if sys.platform.startswith("linux"):
        linux_paths = [
            Path("/usr/bin"),
            Path("/usr/local/bin"),
            Path("/snap/bin"),
        ]
        for p in linux_paths:
            if (p / "ffmpeg").exists():
                return str(p)

    # 5. Rutas conocidas en Windows (WinGet Packages, Links, Program Files)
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


def _ensure_windows_tool_paths() -> None:
    """Añade rutas comunes de Python, FFmpeg, Node.js y Deno al PATH en Windows."""
    if sys.platform != "win32":
        return

    extra_paths = [
        Path(os.environ.get("APPDATA", "")) / "Python" / f"Python{sys.version_info.major}{sys.version_info.minor}" / "Scripts",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
        Path(os.environ.get("PROGRAMFILES", "")) / "ffmpeg" / "bin",
        Path(os.environ.get("USERPROFILE", "")) / "AppData" / "Local" / "ffmpeg" / "bin",
        Path(os.environ.get("PROGRAMFILES", "")) / "nodejs",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "nodejs",
        Path(os.environ.get("USERPROFILE", "")) / ".deno" / "bin",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "deno",
    ]
    current_path = os.environ.get("PATH", "")
    for p in extra_paths:
        if p.exists() and str(p) not in current_path:
            current_path = str(p) + os.pathsep + current_path
    os.environ["PATH"] = current_path


def get_js_runtimes_config() -> Dict[str, Dict[str, Any]]:
    """
    Construye el mapa de runtimes JavaScript soportados por yt-dlp (deno, node, bun, quickjs).
    Asegura que Node.js u otros intérpretes instalados en el sistema sean detectados.
    """
    _ensure_windows_tool_paths()
    runtimes: Dict[str, Dict[str, Any]] = {}
    for rt in ("deno", "node", "bun", "quickjs"):
        rt_path = shutil.which(rt)
        runtimes[rt] = {"path": rt_path} if rt_path else {}
    return runtimes


def find_cookie_file() -> Optional[Path]:
    """Busca un archivo cookies.txt válido en ubicaciones conocidas del proyecto."""
    cookie_candidates = [
        _current_dir / "cookies.txt",
        _current_dir.parent / "cookies.txt",
        Path.cwd() / "cookies.txt",
    ]
    for c_file in cookie_candidates:
        if c_file.is_file() and c_file.stat().st_size > 50:
            return c_file.resolve()
    return None


def _normalize_yt_error(err_str: str) -> str:
    return (err_str or "").replace("\u2019", "'").replace("\u2018", "'").lower()


def _is_age_restricted_error(err_str: str) -> bool:
    norm = _normalize_yt_error(err_str)
    return any(tok in norm for tok in ("confirm your age", "inappropriate for some users", "age-restricted"))


def _is_auth_required_error(err_str: str) -> bool:
    norm = _normalize_yt_error(err_str)
    return _is_age_restricted_error(err_str) or any(
        tok in norm
        for tok in (
            "sign in to confirm",
            "not a bot",
            "login details are needed",
            "use --cookies",
            "cookies-from-browser",
            "members-only",
            "private video",
        )
    )


def _apply_common_ydl_opts(opts: Dict[str, Any], use_cookies: bool = False) -> Dict[str, Any]:
    """Aplica opciones comunes seguras de red, JS runtime, SSL, FFmpeg y cookies a yt-dlp."""
    opts["js_runtimes"] = get_js_runtimes_config()

    # En Windows o entornos con proxy/antivirus (SSL_CERT_FILE), usar almacén del sistema en lugar de solo certifi
    if sys.platform == "win32" or os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE"):
        opts["compat_opts"] = {"no-certifi"}

    ffmpeg_dir = get_ffmpeg_directory()
    if ffmpeg_dir:
        opts["ffmpeg_location"] = ffmpeg_dir

    if use_cookies:
        cookie_file = find_cookie_file()
        if cookie_file:
            opts["cookiefile"] = str(cookie_file)

    return opts


def check_and_ensure_dependencies() -> bool:
    """Verifica si yt_dlp, yt_dlp_ejs, ffmpeg, runtime JS y mutagen están disponibles en el entorno."""
    _ensure_windows_tool_paths()

    # Verificar si yt_dlp se puede importar
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        print("❌ Error: La librería 'yt-dlp' no está instalada en el entorno de Python.")
        print('   Instálala con: pip install -U "yt-dlp[default]"')
        return False

    # Verificar yt_dlp_ejs (solucionador de retos JS requerido por YouTube en yt-dlp moderno)
    ejs_ok = True
    try:
        import yt_dlp_ejs  # noqa: F401
    except ImportError:
        ejs_ok = False
        print("❌ Error: Falta la dependencia 'yt-dlp-ejs' requerida por YouTube para resolver formatos.")
        print('   Instálala con: pip install -U "yt-dlp[default]"')

    # Verificar si existe al menos un runtime JS (node, deno, bun o quickjs)
    has_js_runtime = any(shutil.which(rt) for rt in ("deno", "node", "bun", "quickjs"))
    if not has_js_runtime:
        print("⚠️ Advertencia: No se detectó Node.js ni Deno en el PATH.")
        print("   Algunos formatos de YouTube requieren Node.js (https://nodejs.org) o Deno.")

    # Verificar mutagen para carátulas y metadatos avanzados
    try:
        import mutagen  # noqa: F401
    except ImportError:
        print("⚠️ Advertencia: 'mutagen' no está instalado. Es recomendado para incrustar carátulas.")
        print("   Instálalo con: pip install mutagen")

    # Verificar si ffmpeg está en el PATH o en ubicaciones conocidas
    ffmpeg_dir = get_ffmpeg_directory()
    if ffmpeg_dir:
        if ffmpeg_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
        return ejs_ok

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

    original_id = None
    id_match = re.search(r"(?:v=|youtu\.be/|/shorts/)([0-9A-Za-z_-]{11})", url_or_query)
    if id_match:
        original_id = id_match.group(1)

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
    ydl_opts = _apply_common_ydl_opts({
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
    })

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            search_res = ydl.extract_info(search_query, download=False)
            entries = search_res.get("entries", []) if search_res else []
            for entry in entries:
                vid = entry.get("id")
                if not vid or (original_id and vid == original_id):
                    continue
                try:
                    test_opts = _apply_common_ydl_opts({
                        "format": "bestaudio/best",
                        "skip_download": True,
                        "quiet": True,
                        "no_warnings": True,
                    })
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
        self._last_output_filepath: Optional[Path] = None

    def _emit_event(self, event: ProgressEvent):
        """Emite un evento de progreso al callback configurado si existe."""
        if self.progress_callback:
            try:
                self.progress_callback(event)
            except Exception as e:
                print(f"[Callback Error]: {e}", file=sys.stderr)

    def _extract_info_with_cookie_state(self, url_or_search: str, use_cookies: bool = False) -> tuple[Dict[str, Any], bool]:
        """
        Extrae información y metadatos junto con un indicador booleano de si fue necesario
        utilizar cookies de sesión para completar la extracción.
        """
        import yt_dlp

        query = url_or_search.strip()
        if not (query.startswith("http://") or query.startswith("https://") or query.startswith("ytsearch")):
            query = f"ytsearch1:{query}"

        def _get_opts(with_cookies: bool) -> Dict[str, Any]:
            return _apply_common_ydl_opts({
                "extract_flat": "in_playlist",
                "skip_download": True,
                "quiet": True,
                "no_warnings": True,
            }, use_cookies=with_cookies)

        def _execute(opts_dict: Dict[str, Any]) -> Dict[str, Any]:
            with yt_dlp.YoutubeDL(opts_dict) as ydl:
                res = ydl.extract_info(query, download=False)
                if not res:
                    return {}
                if "entries" in res and res.get("entries"):
                    for entry in res["entries"]:
                        if entry and not entry.get("thumbnail") and entry.get("id"):
                            entry["thumbnail"] = f"https://i.ytimg.com/vi/{entry['id']}/hqdefault.jpg"
                elif not res.get("thumbnail") and res.get("id"):
                    res["thumbnail"] = f"https://i.ytimg.com/vi/{res['id']}/hqdefault.jpg"
                return res

        try:
            return _execute(_get_opts(with_cookies=use_cookies)), (use_cookies and find_cookie_file() is not None)
        except Exception as e:
            err_str = str(e)
            norm_err = _normalize_yt_error(err_str)

            # Si se usaron cookies y falló por formato no disponible o recarga, reintentar SIN cookies
            if use_cookies and ("requested format is not available" in norm_err or "page needs to be reloaded" in norm_err):
                try:
                    return _execute(_get_opts(with_cookies=False)), False
                except Exception:
                    pass

            # Si NO se usaron cookies y YouTube pide autenticación, edad o cookies, reintentar CON cookies si existen
            if not use_cookies and (_is_auth_required_error(err_str) or "requested format is not available" in norm_err):
                if find_cookie_file() is not None:
                    try:
                        return _execute(_get_opts(with_cookies=True)), True
                    except Exception as cookie_exc:
                        err_str = str(cookie_exc)
                        e = cookie_exc

            # Solo buscar alternativa limpia si es restricción de edad (evitar suplantar videos ante bloqueo de bot)
            if _is_age_restricted_error(err_str):
                alt_info = resolve_clean_audio_alternative(query)
                if alt_info:
                    return alt_info, False

            raise e

    def extract_info(self, url_or_search: str, use_cookies: bool = False) -> Dict[str, Any]:
        """
        Extrae información y metadatos de un video, búsqueda o playlist
        sin descargar los archivos.
        Por defecto intenta primero sin cookies para usar los clientes predeterminados de yt-dlp
        y recurre a cookies.txt si YouTube solicita sesión o verificación.
        """
        info, _ = self._extract_info_with_cookie_state(url_or_search, use_cookies=use_cookies)
        return info

    def _calc_overall_percent(self, current_item_percent: float) -> float:
        """Calcula el porcentaje global ponderado en base al elemento actual y el total."""
        if self.total_playlist_items <= 1:
            return round(min(max(current_item_percent, 0.0), 100.0), 1)
        base = (self.current_item_index - 1) / self.total_playlist_items * 100.0
        increment = (min(max(current_item_percent, 0.0), 100.0) / self.total_playlist_items)
        return min(100.0, round(base + increment, 1))

    def _on_postprocess_step(self, step_name: str, info: Dict[str, Any]):
        """Callback invocado por los PostProcessors personalizados de seguimiento."""
        fmt_u = self.config.audio_format.value.upper()
        q_val = self.config.audio_quality.value
        quality_str = f"{q_val} kbps" if q_val != "best" else "Original"
        if fmt_u in ["FLAC", "WAV"]:
            quality_str = "Lossless"

        if step_name == "START_CONVERSION":
            self._emit_event(ProgressEvent(
                status="converting",
                song_title=self.current_song_title,
                percent=100.0,
                percent_str="100%",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
                overall_percent=self._calc_overall_percent(100.0),
                audio_format=fmt_u,
                audio_quality=q_val,
                detail=f"Comprimiendo y convirtiendo audio a {fmt_u} ({quality_str})...",
            ))
        elif step_name == "END_CONVERSION":
            fp = info.get("filepath")
            if fp:
                self._last_output_filepath = Path(fp)
            self._emit_event(ProgressEvent(
                status="conversion_completed",
                song_title=self.current_song_title,
                percent=100.0,
                percent_str="100%",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
                overall_percent=self._calc_overall_percent(100.0),
                audio_format=fmt_u,
                audio_quality=q_val,
                detail=f"Conversión a {fmt_u} completada exitosamente.",
            ))
        elif step_name == "START_TAGGING":
            self._emit_event(ProgressEvent(
                status="tagging",
                song_title=self.current_song_title,
                percent=100.0,
                percent_str="100%",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
                overall_percent=self._calc_overall_percent(100.0),
                audio_format=fmt_u,
                audio_quality=q_val,
                detail="Incrustando carátula HD y etiquetas de metadatos...",
            ))
        elif step_name == "END_TAGGING":
            fp = info.get("filepath")
            if fp:
                self._last_output_filepath = Path(fp)
            self._emit_event(ProgressEvent(
                status="tagging_completed",
                song_title=self.current_song_title,
                percent=100.0,
                percent_str="100%",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
                overall_percent=self._calc_overall_percent(100.0),
                audio_format=fmt_u,
                audio_quality=q_val,
                detail="Metadatos y carátula incrustados correctamente.",
            ))

    def _setup_postprocessor_hooks(self, ydl: Any):
        """Inserta postprocesadores de seguimiento para capturar compresión, metadatos y conversión."""
        current_pps = ydl._pps.get("post_process", [])
        new_pps = []
        metadata_or_thumb_seen = False

        for pp in current_pps:
            pp_cls_name = pp.__class__.__name__
            if "ExtractAudio" in pp_cls_name:
                new_pps.append(StepCallbackPP("START_CONVERSION", self._on_postprocess_step))
                new_pps.append(pp)
                new_pps.append(StepCallbackPP("END_CONVERSION", self._on_postprocess_step))
            elif "Metadata" in pp_cls_name or "Thumbnail" in pp_cls_name:
                if not metadata_or_thumb_seen:
                    new_pps.append(StepCallbackPP("START_TAGGING", self._on_postprocess_step))
                    metadata_or_thumb_seen = True
                new_pps.append(pp)
            else:
                new_pps.append(pp)

        if metadata_or_thumb_seen:
            new_pps.append(StepCallbackPP("END_TAGGING", self._on_postprocess_step))

        ydl._pps["post_process"] = new_pps

    def _on_yt_progress(self, d: Dict[str, Any]):
        """Hook interno de progreso de yt-dlp."""
        status = d.get("status")
        fmt_u = self.config.audio_format.value.upper()
        q_val = self.config.audio_quality.value

        if status == "downloading":
            total_bytes = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes") or 0
            
            percent = (downloaded / total_bytes * 100) if total_bytes > 0 else 0.0
            
            raw_percent_str = d.get("_percent_str", f"{percent:.1f}%")
            clean_percent_str = re.sub(r'\x1b\[[0-9;]*m', '', raw_percent_str).strip()
            
            speed_str = re.sub(r'\x1b\[[0-9;]*m', '', d.get("_speed_str", "N/A")).strip()
            eta_str = re.sub(r'\x1b\[[0-9;]*m', '', d.get("_eta_str", "N/A")).strip()

            overall_pct = self._calc_overall_percent(percent)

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
                overall_percent=overall_pct,
                audio_format=fmt_u,
                audio_quality=q_val,
                detail=f"Descargando flujo de audio: {clean_percent_str}",
            )
            self._emit_event(event)

        elif status == "finished":
            self._emit_event(ProgressEvent(
                status="stream_finished",
                song_title=self.current_song_title,
                percent=100.0,
                percent_str="100%",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                playlist_title=self.current_playlist_title,
                overall_percent=self._calc_overall_percent(100.0),
                audio_format=fmt_u,
                audio_quality=q_val,
                file_path=d.get("filename"),
                detail="Descarga de flujo completada (100%). Iniciando conversión...",
            ))

    def _build_ydl_options(self, target_dir: Path, use_cookies: bool = False) -> Dict[str, Any]:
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
            "ignoreerrors": False,
            "nooverwrites": True,
            "restrictfilenames": False,
            "windowsfilenames": True,
            "writethumbnail": self.config.embed_thumbnail,
            "retries": self.config.max_retries,
            "fragment_retries": self.config.max_retries,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
        }

        return _apply_common_ydl_opts(ydl_opts, use_cookies=use_cookies)

    def _format_download_error(self, exc: Exception) -> str:
        """Devuelve un mensaje de error claro y accionable cuando YouTube bloquea o falla."""
        err_str = str(exc)
        norm = _normalize_yt_error(err_str)
        if "sign in to confirm" in norm or "not a bot" in norm:
            if find_cookie_file() is None:
                return (
                    "YouTube solicitó verificación de sesión ('Sign in to confirm you're not a bot'). "
                    "Inicia sesión en YouTube en el navegador con la extensión CrisDescarga para sincronizar tus cookies."
                )
            return (
                "YouTube rechazó la descarga solicitando verificación de sesión/cookies. "
                "Asegúrate de tener sesión iniciada en YouTube en tu navegador y recarga la página."
            )
        return err_str

    def download(
        self,
        url_or_search: str,
        config_override: Optional[DownloadConfig] = None,
        selected_indices: Optional[List[int]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Dict[str, Any]:
        """
        Ejecuta la descarga de un video, búsqueda o playlist completa con reporte en tiempo real.
        """
        import yt_dlp

        active_config = config_override or self.config
        query = url_or_search.strip()
        if not (query.startswith("http://") or query.startswith("https://") or query.startswith("ytsearch")):
            query = f"ytsearch1:{query}"

        fmt_u = active_config.audio_format.value.upper()
        q_val = active_config.audio_quality.value

        # 1. Extraer metadatos preliminares
        self._emit_event(ProgressEvent(
            status="extracting",
            song_title=query,
            audio_format=fmt_u,
            audio_quality=q_val,
            detail="Consultando información de audio y metadatos...",
        ))

        try:
            info, used_cookies = self._extract_info_with_cookie_state(query, use_cookies=False)
        except Exception as e:
            err_msg = f"Error al obtener información de la URL/Búsqueda: {self._format_download_error(e)}"
            self._emit_event(ProgressEvent(status="error", error_message=err_msg, audio_format=fmt_u, audio_quality=q_val))
            return {"success": False, "error": err_msg, "downloaded": [], "failed": []}

        if not info:
            err_msg = "No se encontró ningún video o contenido disponible."
            self._emit_event(ProgressEvent(status="error", error_message=err_msg, audio_format=fmt_u, audio_quality=q_val))
            return {"success": False, "error": err_msg, "downloaded": [], "failed": []}

        # 2. Detectar si es playlist (excluyendo búsquedas individuales de ytsearch)
        is_search = query.startswith("ytsearch") or query.startswith("ytsearch1:")
        is_playlist = ("_type" in info and info["_type"] == "playlist" or "entries" in info) and not is_search
        entries = info.get("entries", []) if is_playlist else [info]
        entries = [e for e in entries if e]

        # Filtrar por selected_indices si fue solicitado
        if is_playlist and selected_indices and len(selected_indices) > 0:
            selected_set = set(selected_indices)
            entries = [e for idx, e in enumerate(entries, start=1) if idx in selected_set]

        if not entries:
            err_msg = "No se encontraron pistas válidas para descargar."
            self._emit_event(ProgressEvent(status="error", error_message=err_msg, audio_format=fmt_u, audio_quality=q_val))
            return {"success": False, "error": err_msg, "downloaded": [], "failed": []}

        self.total_playlist_items = len(entries)

        if is_playlist:
            self.current_playlist_title = info.get("title") or "Playlist"
        else:
            self.current_playlist_title = None

        # 3. Determinar directorio de destino
        target_dir = active_config.resolve_output_path(self.current_playlist_title)

        # Emitir evento de inicio de sesión
        first_title = info.get("title") or (entries[0].get("title") if entries else "Audio")
        self._emit_event(ProgressEvent(
            status="session_start",
            song_title=clean_song_title(first_title) if active_config.clean_filenames else first_title,
            playlist_title=self.current_playlist_title,
            total_items=self.total_playlist_items,
            audio_format=fmt_u,
            audio_quality=q_val,
            detail=str(target_dir),
        ))

        downloaded_items: List[str] = []
        failed_items: List[str] = []
        last_error_message: Optional[str] = None
        was_cancelled = False

        # 4. Iniciar la descarga y conversión con yt_dlp (reutilizando instancias según uso de cookies)
        ydl_instances: Dict[bool, Any] = {}

        def _get_ydl(with_cookies: bool):
            if with_cookies not in ydl_instances:
                opts = self._build_ydl_options(target_dir, use_cookies=with_cookies)
                inst = yt_dlp.YoutubeDL(opts)
                self._setup_postprocessor_hooks(inst)
                ydl_instances[with_cookies] = inst
            return ydl_instances[with_cookies]

        try:
            for idx, entry in enumerate(entries, start=1):
                if cancel_check and cancel_check():
                    was_cancelled = True
                    last_error_message = "Descarga cancelada por el usuario."
                    self._emit_event(ProgressEvent(
                        status="error",
                        error_message=last_error_message,
                        current_item=idx,
                        total_items=self.total_playlist_items,
                        audio_format=fmt_u,
                        audio_quality=q_val,
                    ))
                    break

                self.current_item_index = idx
                self._last_output_filepath = None
                raw_title = entry.get("title", f"Pista {idx}")
                self.current_song_title = clean_song_title(raw_title) if active_config.clean_filenames else raw_title

                self._emit_event(ProgressEvent(
                    status="starting",
                    song_title=self.current_song_title,
                    current_item=self.current_item_index,
                    total_items=self.total_playlist_items,
                    playlist_title=self.current_playlist_title,
                    overall_percent=self._calc_overall_percent(0.0),
                    audio_format=fmt_u,
                    audio_quality=q_val,
                ))

                entry_url = entry.get("webpage_url") or entry.get("url") or (f"https://www.youtube.com/watch?v={entry.get('id')}" if entry.get('id') else query)

                try:
                    try:
                        ret_code = _get_ydl(used_cookies).download([entry_url])
                    except Exception as first_ex:
                        first_err_str = str(first_ex)
                        first_norm = _normalize_yt_error(first_err_str)
                        retried_ok = False

                        # Si falló sin cookies y existe cookies.txt, reintentar con cookies
                        if not used_cookies and (_is_auth_required_error(first_err_str) or "requested format is not available" in first_norm) and find_cookie_file() is not None:
                            try:
                                ret_code = _get_ydl(True).download([entry_url])
                                retried_ok = True
                            except Exception as cookie_ex:
                                first_ex = cookie_ex
                                first_err_str = str(cookie_ex)
                        # Si falló con cookies por formato/recarga, probar sin cookies
                        elif used_cookies and ("requested format is not available" in first_norm or "page needs to be reloaded" in first_norm):
                            try:
                                ret_code = _get_ydl(False).download([entry_url])
                                retried_ok = True
                            except Exception as nocookie_ex:
                                first_ex = nocookie_ex
                                first_err_str = str(nocookie_ex)

                        # Si sigue fallando exclusivamente por restricción de edad, buscar audio oficial limpio
                        if not retried_ok and _is_age_restricted_error(first_err_str):
                            alt_info = resolve_clean_audio_alternative(entry_url)
                            alt_url = alt_info.get("webpage_url") or alt_info.get("url") if alt_info else None
                            if alt_url:
                                ret_code = _get_ydl(False).download([alt_url])
                                retried_ok = True

                        if not retried_ok:
                            raise first_ex

                    if ret_code == 0:
                        downloaded_items.append(self.current_song_title)

                        # Buscar el archivo generado en target_dir (priorizando filepath capturado por el postprocesador)
                        matched_file = self._last_output_filepath if (self._last_output_filepath and self._last_output_filepath.is_file()) else None
                        file_size_mb = 0.0
                        if not matched_file:
                            for cand in target_dir.glob("*.*"):
                                if cand.is_file() and cand.suffix.lower() in [".mp3", ".m4a", ".flac", ".wav", ".opus"]:
                                    if (self.current_song_title.lower() in cand.name.lower()) or (raw_title.lower() in cand.name.lower()):
                                        matched_file = cand
                                        break
                        if matched_file:
                            try:
                                file_size_mb = round(matched_file.stat().st_size / (1024 * 1024), 2)
                            except Exception:
                                pass

                        # Incrustar letra en el archivo de audio si está habilitado
                        if active_config.embed_lyrics and matched_file:
                            artist_name = entry.get("artist") or entry.get("uploader")
                            lyrics_ok = fetch_and_embed_lyrics(matched_file, self.current_song_title, artist_name)
                            self._emit_event(ProgressEvent(
                                status="lyrics",
                                song_title=self.current_song_title,
                                current_item=self.current_item_index,
                                total_items=self.total_playlist_items,
                                playlist_title=self.current_playlist_title,
                                overall_percent=self._calc_overall_percent(100.0),
                                audio_format=fmt_u,
                                audio_quality=q_val,
                                detail="Letra sincronizada incrustada correctamente." if lyrics_ok else "Sin letra disponible (omitido).",
                            ))

                        self._emit_event(ProgressEvent(
                            status="finished_item",
                            song_title=self.current_song_title,
                            percent=100.0,
                            percent_str="100%",
                            current_item=self.current_item_index,
                            total_items=self.total_playlist_items,
                            playlist_title=self.current_playlist_title,
                            overall_percent=self._calc_overall_percent(100.0),
                            audio_format=fmt_u,
                            audio_quality=q_val,
                            file_path=str(matched_file) if matched_file else None,
                            file_size_mb=file_size_mb,
                            detail=f"Completado exitosamente en formato {fmt_u}.",
                        ))
                    else:
                        failed_items.append(self.current_song_title)
                        last_error_message = f"yt-dlp finalizó con código de error ({ret_code})."
                        self._emit_event(ProgressEvent(
                            status="error",
                            song_title=self.current_song_title,
                            error_message=last_error_message,
                            current_item=self.current_item_index,
                            total_items=self.total_playlist_items,
                            audio_format=fmt_u,
                            audio_quality=q_val,
                        ))
                except Exception as ex:
                    failed_items.append(self.current_song_title)
                    last_error_message = self._format_download_error(ex)
                    self._emit_event(ProgressEvent(
                        status="error",
                        song_title=self.current_song_title,
                        error_message=last_error_message,
                        current_item=self.current_item_index,
                        total_items=self.total_playlist_items,
                        audio_format=fmt_u,
                        audio_quality=q_val,
                    ))
        finally:
            for inst in ydl_instances.values():
                try:
                    inst.close()
                except Exception:
                    pass

        success = len(downloaded_items) > 0 and not was_cancelled

        if success:
            self._emit_event(ProgressEvent(
                status="finished",
                song_title=f"{len(downloaded_items)}/{self.total_playlist_items} canciones descargadas",
                percent=100.0,
                percent_str="100%",
                current_item=len(downloaded_items),
                total_items=self.total_playlist_items,
                overall_percent=100.0,
                audio_format=fmt_u,
                audio_quality=q_val,
                detail=str(target_dir),
            ))
        elif not was_cancelled and not failed_items:
            self._emit_event(ProgressEvent(
                status="error",
                song_title=self.current_song_title or "Error de descarga",
                error_message=last_error_message or "No se pudo descargar ninguna pista.",
                current_item=self.current_item_index,
                total_items=self.total_playlist_items,
                audio_format=fmt_u,
                audio_quality=q_val,
            ))

        return {
            "success": success,
            "error": None if success else last_error_message,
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
    """Callback para mostrar estados y barras de progreso en consola."""
    console_reporter.handle_event(event)


def interactive_wizard() -> None:
    """Guía interactiva paso a paso para el usuario en consola."""
    print_youtube_banner(
        title="CRISDESCARGA MÚSICA",
        subtitle="● MODO INTERACTIVO",
        music_dir=DEFAULT_OUTPUT_DIR,
        extra_info=[
            "\033[97m\033[1mModo de Uso:\033[0m      Descargas directas en Alta Fidelidad (YouTube & Music)",
            "\033[97m\033[1mFormatos:\033[0m         MP3 (320k), FLAC, M4A, WAV, OPUS con metadatos",
            "\033[97m\033[1mEstado Sistema:\033[0m   \033[91m\033[1m[ LISTO PARA PROCESAR ENTRADAS ]\033[0m",
        ],
    )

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
