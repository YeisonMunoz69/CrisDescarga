#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎵 Descargador de Música de YouTube
===================================
Descarga música de YouTube con la mejor calidad de audio posible.
Soporta videos individuales y playlists completas.

Uso:
    python music_downloader.py <URL>
    python music_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID"
    python music_downloader.py "https://www.youtube.com/playlist?list=PLAYLIST_ID"

Autor: Modernizado para Windows con yt-dlp
"""

import os
import sys
import subprocess
from pathlib import Path

# Configurar encoding UTF-8 para consola en Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

# Configuración
OUTPUT_DIR = Path(__file__).parent / "Musica"
AUDIO_FORMAT = "mp3"
AUDIO_QUALITY = "320"  # 320kbps - máxima calidad para MP3


def check_dependencies():
    """Verificar que yt-dlp y ffmpeg estén instalados."""
    missing = []
    
    # Verificar yt-dlp
    try:
        subprocess.run(["yt-dlp", "--version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        missing.append("yt-dlp")
    
    # Verificar ffmpeg
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        missing.append("ffmpeg")
    
    if missing:
        print("❌ Faltan las siguientes dependencias:")
        for dep in missing:
            print(f"   - {dep}")
        print("\n📦 Para instalar:")
        if "yt-dlp" in missing:
            print("   pip install yt-dlp")
        if "ffmpeg" in missing:
            print("   Descarga FFmpeg de: https://ffmpeg.org/download.html")
            print("   O usa: winget install ffmpeg")
        return False
    return True


def download_music(url: str):
    """
    Descarga música de YouTube con la mejor calidad de audio.
    
    Args:
        url: URL de video o playlist de YouTube
    """
    # Crear directorio de salida
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Configuración de yt-dlp para mejor calidad de audio
    output_template = str(OUTPUT_DIR / "%(title)s.%(ext)s")
    
    command = [
        "yt-dlp",
        # Extraer solo audio
        "-x",
        "--audio-format", AUDIO_FORMAT,
        "--audio-quality", AUDIO_QUALITY + "K",
        # Metadatos
        "--embed-thumbnail",           # Añadir miniatura como cover
        "--convert-thumbnails", "jpg", # Convertir a jpg para compatibilidad con mp3
        "--embed-metadata",            # Añadir metadatos
        "--add-metadata",              # Compatibilidad adicional
        # Opciones de resiliencia
        "--force-ipv4",                # Forzar IPv4 (más estable)
        "--sleep-requests", "1",       # Pausa entre requests
        "--retries", "10",             # Reintentar descargas
        "--fragment-retries", "10",    # Reintentar fragmentos
        # Opciones de descarga
        "--ignore-errors",             # Continuar si hay errores en playlist
        "--no-overwrites",             # No sobrescribir archivos existentes
        "--restrict-filenames",        # Nombres de archivo seguros
        # Salida
        "-o", output_template,
        # Progreso
        "--progress",
        "--console-title",
        # URL
        url
    ]
    
    print(f"\n🎵 Descargando música de YouTube...")
    print(f"📁 Destino: {OUTPUT_DIR}")
    print(f"🎧 Formato: {AUDIO_FORMAT.upper()} @ {AUDIO_QUALITY}kbps")
    print("-" * 50)
    
    try:
        result = subprocess.run(command, check=False)
        
        if result.returncode == 0:
            print("\n" + "=" * 50)
            print("✅ ¡Descarga completada exitosamente!")
            print(f"📂 Archivos guardados en: {OUTPUT_DIR}")
        else:
            print("\n⚠️ La descarga finalizó con algunos errores.")
            print("   Algunos videos pueden no haberse descargado.")
            
    except FileNotFoundError:
        print("❌ Error: yt-dlp no está instalado.")
        print("   Instálalo con: pip install yt-dlp")
        sys.exit(1)


def download_best_quality(url: str):
    """
    Descarga con la mejor calidad posible (FLAC/WAV si está disponible).
    """
    OUTPUT_DIR.mkdir(exist_ok=True)
    output_template = str(OUTPUT_DIR / "%(title)s.%(ext)s")
    
    command = [
        "yt-dlp",
        # Mejor audio disponible sin conversión
        "-f", "bestaudio",
        "--extract-audio",
        # Metadatos
        "--embed-thumbnail",
        "--embed-metadata",
        # Opciones
        "--ignore-errors",
        "--no-overwrites",
        "--restrict-filenames",
        "-o", output_template,
        "--progress",
        url
    ]
    
    print(f"\n🎵 Descargando con mejor calidad disponible...")
    print(f"📁 Destino: {OUTPUT_DIR}")
    print("-" * 50)
    
    subprocess.run(command, check=False)
    print(f"\n✅ Descarga completada. Archivos en: {OUTPUT_DIR}")


def show_help():
    """Muestra la ayuda del programa."""
    help_text = """
🎵 Descargador de Música de YouTube
====================================

USO:
    python music_downloader.py <URL>
    python music_downloader.py [OPCIÓN] <URL>

OPCIONES:
    -h, --help      Muestra esta ayuda
    -b, --best      Descarga con la mejor calidad sin convertir
    
EJEMPLOS:
    # Descargar un video
    python music_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    
    # Descargar una playlist completa
    python music_downloader.py "https://www.youtube.com/playlist?list=PLxxxxxx"
    
    # Descargar con máxima calidad (sin conversión a MP3)
    python music_downloader.py -b "https://www.youtube.com/watch?v=VIDEO_ID"

NOTAS:
    - Por defecto descarga en MP3 @ 320kbps
    - Los archivos se guardan en la carpeta 'Musica/'
    - Soporta videos individuales y playlists
    """
    print(help_text)


def main():
    """Función principal."""
    if len(sys.argv) < 2:
        print("❌ Error: Debes proporcionar una URL")
        print("   Uso: python music_downloader.py <URL>")
        print("   Ayuda: python music_downloader.py --help")
        sys.exit(1)
    
    arg = sys.argv[1]
    
    # Mostrar ayuda
    if arg in ["-h", "--help"]:
        show_help()
        sys.exit(0)
    
    # Verificar dependencias
    if not check_dependencies():
        sys.exit(1)
    
    # Modo mejor calidad
    if arg in ["-b", "--best"]:
        if len(sys.argv) < 3:
            print("❌ Error: Falta la URL")
            sys.exit(1)
        download_best_quality(sys.argv[2])
    else:
        # Descarga estándar MP3 320kbps
        download_music(arg)


if __name__ == "__main__":
    main()
