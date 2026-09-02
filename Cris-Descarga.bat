@echo off
title CrisDescarga
cd /d "%~dp0"
cls

echo ========================================================
echo   Iniciando CrisDescarga (Modo Portable USB / Local)
echo ========================================================
echo.

REM 1. Probar si el entorno virtual .venv existe y es FUNCIONAL en este equipo
set "VENV_OK=0"
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" -c "import fastapi, yt_dlp, uvicorn" >nul 2>&1
    if not errorlevel 1 set "VENV_OK=1"
)

if "%VENV_OK%"=="1" (
    echo [OK] Entorno virtual verificado correctamente.
    echo Iniciando servidor web local...
    "%~dp0.venv\Scripts\python.exe" "%~dp0codigo\server.py"
    goto :fin
)

REM 2. Si el .venv es de otro PC o está incompleto, recrearlo automáticamente
echo --------------------------------------------------------
echo [AVISO] Se detecto un equipo nuevo o un entorno no configurado.
echo Recreando el entorno .venv automaticamente para este PC...
echo --------------------------------------------------------
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] No se encontro Python instalado en este equipo.
    echo Por favor instala Python 3.10 o superior desde https://www.python.org/
    echo Asegurate de marcar la casilla "Add python.exe to PATH" durante la instalacion.
    echo.
    pause
    goto :fin
)

echo 1/3 Eliminando entorno anterior incompatible si existia...
if exist "%~dp0.venv" (
    rd /s /q "%~dp0.venv" >nul 2>&1
)

echo 2/3 Creando nuevo entorno virtual .venv local...
python -m venv "%~dp0.venv"
if not exist "%~dp0.venv\Scripts\pip.exe" (
    echo [ERROR] No se pudo generar el entorno virtual. Intentando con Python directo...
    python "%~dp0codigo\server.py"
    goto :fin
)

echo 3/3 Instalando librerias necesarias (FastAPI, yt-dlp, etc.)...
"%~dp0.venv\Scripts\pip.exe" install --upgrade pip --quiet
"%~dp0.venv\Scripts\pip.exe" install -r "%~dp0codigoequirements.txt"

echo.
echo ========================================================
echo   [EXITO] Entorno configurado con exito para este PC!
echo   Iniciando CrisDescarga...
echo ========================================================
echo.
"%~dp0.venv\Scripts\python.exe" "%~dp0codigo\server.py"

:fin
if errorlevel 1 (
    echo.
    echo Hubo un inconveniente al ejecutar la aplicacion.
    echo Presiona cualquier tecla para salir...
    pause > nul
)
