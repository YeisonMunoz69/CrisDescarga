@echo off
title Configurar CrisDescarga en Nuevo Equipo
cd /d "%~dp0"
cls

echo ================================================================
echo     CRISDESCARGA - ASISTENTE DE CONFIGURACION PARA NUEVO PC
echo ================================================================
echo Este asistente preparara el entorno virtual (.venv) y descargara
echo todas las dependencias necesarias en este computador.
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] No se encontro Python en el sistema.
    echo.
    echo Para continuar, instala Python 3 (3.10 o superior):
    echo 1. Descargalo desde: https://www.python.org/downloads/
    echo 2. IMPORTANTE: Marca la casilla "Add python.exe to PATH"
    echo.
    pause
    exit /b 1
)

python --version
echo.
echo Paso 1: Limpiando carpetas temporales y .venv anterior...
if exist "%~dp0.venv" rd /s /q "%~dp0.venv" >nul 2>&1

echo Paso 2: Creando entorno virtual .venv local...
python -m venv "%~dp0.venv"
if not exist "%~dp0.venv\Scripts\pip.exe" (
    echo [ERROR] Fallo la creacion de .venv. Verifica los permisos de la carpeta.
    pause
    exit /b 1
)

echo Paso 3: Instalando dependencias actualizadas desde codigo\requirements.txt...
"%~dp0.venv\Scripts\pip.exe" install --upgrade pip
"%~dp0.venv\Scripts\pip.exe" install -r "%~dp0codigoequirements.txt"

echo.
echo ================================================================
echo   [COMPLETADO] CrisDescarga quedo 100%% configurado en este PC!
echo   Ya puedes abrir "Cris-Descarga.exe" para usar el programa.
echo ================================================================
echo.
pause
