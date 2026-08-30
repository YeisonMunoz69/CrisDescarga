@echo off
title CrisDescarga
cd /d "%~dp0"
cls

echo ========================================================
echo   Iniciando CrisDescarga (Modo Portable USB)...
echo   Abriendo la interfaz web local en tu navegador
echo ========================================================
echo.

REM 1. Verificar si existe el entorno virtual local .venv en la raiz o en codigo/
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0codigo\server.py"
    goto :fin
)

if exist "%~dp0codigo\.venv\Scripts\python.exe" (
    "%~dp0codigo\.venv\Scripts\python.exe" "%~dp0codigo\server.py"
    goto :fin
)

REM 2. Si no existe .venv pero existe Python en el sistema, crearlo automaticamente
where python >nul 2>&1
if %errorlevel% equ 0 (
    echo [Configurando primer inicio portable...]
    echo Creando entorno virtual .venv en la memoria USB...
    python -m venv "%~dp0.venv"
    if exist "%~dp0.venv\Scripts\pip.exe" (
        echo Instalando dependencias del backend...
        "%~dp0.venv\Scripts\pip.exe" install -r "%~dp0codigo\requirements.txt" --quiet
        echo.
        echo [Listo] Iniciando servidor...
        "%~dp0.venv\Scripts\python.exe" "%~dp0codigo\server.py"
        goto :fin
    )
)

REM 3. Intentar ejecucion directa con el Python del sistema como respaldo
python "%~dp0codigo\server.py"

:fin
if errorlevel 1 (
    echo.
    echo Hubo un problema al iniciar el servidor local.
    echo Presiona cualquier tecla para salir...
    pause > nul
)
