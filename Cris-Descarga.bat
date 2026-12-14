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
    "%~dp0.venv\Scripts\python.exe" -c "import fastapi, yt_dlp, yt_dlp_ejs, uvicorn, mutagen, requests" >nul 2>&1
    if not errorlevel 1 (
        set "VENV_OK=1"
    ) else (
        "%~dp0.venv\Scripts\python.exe" -c "import sys; sys.exit(0)" >nul 2>&1
        if not errorlevel 1 if exist "%~dp0.venv\Scripts\pip.exe" (
            echo [AVISO] Actualizando dependencias faltantes en .venv...
            "%~dp0.venv\Scripts\pip.exe" install --upgrade -r "%~dp0codigo\requirements.txt"
            "%~dp0.venv\Scripts\python.exe" -c "import fastapi, yt_dlp, yt_dlp_ejs, uvicorn, mutagen, requests" >nul 2>&1
            if not errorlevel 1 set "VENV_OK=1"
        )
    )
)

if "%VENV_OK%"=="1" (
    echo [OK] Entorno verificado correctamente.
    echo Iniciando servidor web local...
    "%~dp0.venv\Scripts\python.exe" "%~dp0codigo\server.py"
    goto :fin
)

REM 2. Si el .venv es de otro PC o está incompleto, auto-repararlo
echo --------------------------------------------------------
echo [AVISO] Configurando entorno automaticamente para este PC...
echo --------------------------------------------------------
echo.

set "PY_CMD="
where python >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
) else (
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%PATH%"
    ) else if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python311;%LOCALAPPDATA%\Programs\Python\Python311\Scripts;%PATH%"
    )
)

if "%PY_CMD%"=="" (
    echo Python 3 no fue detectado. Descargando instalador oficial...
    set "INSTALLER_PATH=%TEMP%\python_installer_crisdescarga.exe"
    curl.exe -L "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe" -o "%INSTALLER_PATH%" >nul 2>&1
    if not exist "%INSTALLER_PATH%" (
        powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; (New-Object Net.WebClient).DownloadFile('https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe', '%INSTALLER_PATH%')" >nul 2>&1
    )
    if exist "%INSTALLER_PATH%" (
        echo Instalando Python 3 silenciosamente...
        "%INSTALLER_PATH%" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_pip=1 SimpleInstall=1
        del /f /q "%INSTALLER_PATH%" >nul 2>&1
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%PATH%"
        set "PY_CMD=python"
    ) else (
        echo [ERROR] No se pudo instalar Python automaticamente.
        echo Instala Python desde https://www.python.org/downloads/
        pause
        goto :fin
    )
)

if exist "%~dp0.venv" rd /s /q "%~dp0.venv" >nul 2>&1
%PY_CMD% -m venv "%~dp0.venv"

if exist "%~dp0.venv\Scripts\pip.exe" (
    echo Instalando librerias necesarias...
    "%~dp0.venv\Scripts\pip.exe" install --upgrade pip --quiet
    "%~dp0.venv\Scripts\pip.exe" install -r "%~dp0codigo\requirements.txt"
    echo.
    echo [Listo] Iniciando CrisDescarga...
    "%~dp0.venv\Scripts\python.exe" "%~dp0codigo\server.py"
    goto :fin
)

:fin
if errorlevel 1 (
    echo.
    echo Presiona cualquier tecla para salir...
    pause > nul
)
