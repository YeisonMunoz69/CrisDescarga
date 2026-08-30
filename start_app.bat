@echo off
title CrisDescarga
cls
echo ========================================================
echo   Iniciando CrisDescarga...
echo   Abriendo la interfaz web local en tu navegador
echo ========================================================
echo.
python server.py
if errorlevel 1 (
    echo.
    echo Hubo un problema al iniciar el servidor local.
    echo Presiona cualquier tecla para salir...
    pause > nul
)
