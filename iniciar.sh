#!/usr/bin/env bash
# ============================================================================
# CrisDescarga Studio - Lanzador Automatico para macOS y Linux
# ============================================================================

set -e

# Asegurar que el directorio de trabajo sea la raiz del proyecto
cd "$(dirname "$0")"

echo "======================================================================"
echo "Iniciando CrisDescarga Studio en macOS / Linux..."
echo "======================================================================"

# 1. Verificar si Python 3 esta disponible en el sistema
if ! command -v python3 &>/dev/null; then
    echo "[ERROR] Python 3 no esta instalado o no se encuentra en el PATH."
    echo ""
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "Para instalarlo en macOS mediante Homebrew ejecuta:"
        echo "  brew install python ffmpeg"
    else
        echo "Para instalarlo en Linux (Debian / Ubuntu / Mint):"
        echo "  sudo apt update && sudo apt install -y python3 python3-venv ffmpeg"
        echo "En Fedora / RHEL:"
        echo "  sudo dnf install -y python3 ffmpeg"
        echo "En Arch / Manjaro:"
        echo "  sudo pacman -S python ffmpeg"
    fi
    exit 1
fi

# 2. Verificar o inicializar el entorno virtual .venv
if [ ! -d ".venv" ] || [ ! -f ".venv/bin/python" ]; then
    echo "[INFO] Configurando entorno virtual .venv por primera vez..."
    python3 -m venv .venv || {
        echo "[ERROR] Fallo la creacion de .venv."
        echo "Si estas en Ubuntu/Debian instala: sudo apt install -y python3-venv"
        exit 1
    }
    source .venv/bin/activate
    echo "[INFO] Instalando librerias del proyecto (FastAPI, yt-dlp, uvicorn)..."
    pip install --upgrade pip --quiet
    pip install -r codigo/requirements.txt --quiet
else
    source .venv/bin/activate
    if ! python3 -c "import fastapi, yt_dlp, yt_dlp_ejs, uvicorn, mutagen, requests" >/dev/null 2>&1; then
        echo "[INFO] Actualizando dependencias del proyecto (yt-dlp[default], yt-dlp-ejs)..."
        pip install --upgrade -r codigo/requirements.txt --quiet
    fi
fi

# 3. Iniciar el servidor local
exec python3 codigo/server.py
