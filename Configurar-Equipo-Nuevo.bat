@echo off
title Configurar CrisDescarga en Nuevo Equipo
cd /d "%~dp0"
cls

echo ================================================================
echo     CRISDESCARGA - ASISTENTE DE INSTALACION Y CONFIGURACION
echo ================================================================
echo Este asistente verificara Python, creara el entorno virtual
echo y configurara todo automaticamente para este computador.
echo.

REM 1. Verificar si Python ya está instalado
set "PY_CMD="
where python >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
) else (
    REM Buscar en rutas conocidas de usuario
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%PATH%"
    ) else if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python311;%LOCALAPPDATA%\Programs\Python\Python311\Scripts;%PATH%"
    ) else if exist "%ProgramFiles%\Python312\python.exe" (
        set "PY_CMD=%ProgramFiles%\Python312\python.exe"
        set "PATH=%ProgramFiles%\Python312;%ProgramFiles%\Python312\Scripts;%PATH%"
    )
)

REM 2. Si Python no existe, descargarlo e instalarlo automáticamente
if "%PY_CMD%"=="" (
    echo [1/4] Python 3 no esta instalado en este computador.
    echo       Descargando e instalando Python 3 automaticamente...
    echo.

    set "INSTALLER_PATH=%TEMP%\python_installer_crisdescarga.exe"
    
    REM Intentar descarga con curl.exe de Windows
    curl.exe -L "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe" -o "%INSTALLER_PATH%" >nul 2>&1
    if not exist "%INSTALLER_PATH%" (
        REM Respaldo con PowerShell si curl no está disponible
        powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; (New-Object Net.WebClient).DownloadFile('https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe', '%INSTALLER_PATH%')" >nul 2>&1
    )

    if exist "%INSTALLER_PATH%" (
        echo [2/4] Ejecutando instalador silencioso de Python 3...
        "%INSTALLER_PATH%" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_pip=1 SimpleInstall=1
        del /f /q "%INSTALLER_PATH%" >nul 2>&1

        REM Actualizar PATH de la sesión actual
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%PATH%"
        set "PY_CMD=python"
    ) else (
        echo [ERROR] No se pudo descargar el instalador automaticamente.
        echo Por favor instala Python 3 manualmente desde: https://www.python.org/downloads/
        echo y asegurate de marcar "Add python.exe to PATH".
        echo.
        pause
        exit /b 1
    )
)

echo [OK] Python detectado:
%PY_CMD% --version
echo.

REM 3. Limpiar .venv anterior si no pertenece a este equipo
echo [3/4] Preparando entorno virtual .venv local...
if exist "%~dp0.venv" rd /s /q "%~dp0.venv" >nul 2>&1

%PY_CMD% -m venv "%~dp0.venv"
if not exist "%~dp0.venv\Scripts\pip.exe" (
    echo [ERROR] No se pudo generar el entorno virtual.
    pause
    exit /b 1
)

REM 4. Instalar librerías de requirements.txt
echo [4/4] Instalando dependencias (FastAPI, yt-dlp, mutagen, etc.)...
"%~dp0.venv\Scripts\pip.exe" install --upgrade pip --quiet
"%~dp0.venv\Scripts\pip.exe" install -r "%~dp0codigo\requirements.txt"

echo.
echo ================================================================
echo   [COMPLETADO] CrisDescarga quedo 100%% configurado en este PC!
echo   Ya puedes abrir "Cris-Descarga.exe" para usar el programa.
echo ================================================================
echo.
pause
