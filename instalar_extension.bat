@echo off
title Instalar Extension CrisDescarga
cd /d "%~dp0"
cls

echo ========================================================
echo   Instalador de Extension CrisDescarga para Navegador
echo ========================================================
echo.
echo Para instalar la extension en tu navegador (Chrome, Edge, Brave, Opera):
echo.
echo  1. Se abrira la pagina de Extensiones de tu navegador.
echo  2. Activa el "Modo Desarrollador" (Developer mode) en la esquina superior.
echo  3. Haz clic en "Cargar extension descomprimida" (Load unpacked).
echo  4. Selecciona la carpeta:
echo     "%~dp0codigo\extension"
echo.
echo ========================================================
echo.
echo Presiona cualquier tecla para abrir la pagina de extensiones...
pause > nul

REM Intentar abrir en Chrome, Edge o navegador predeterminado
start chrome://extensions/ 2>nul || start edge://extensions/ 2>nul || start https://google.com

explorer.exe /select,"%~dp0codigo\extension\manifest.json"
