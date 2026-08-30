#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para generar el acceso directo oficial 'CrisDescarga.lnk' con icono
personalizado 'app.ico' y el archivo 'autorun.inf' para unidades USB.
"""

import os
import subprocess
from pathlib import Path

def create_windows_shortcut():
    code_dir = Path(__file__).resolve().parent
    base_dir = code_dir.parent if code_dir.name in ["codigo", "src"] else code_dir
    bat_path = base_dir / "Iniciar-Aplicacion-web.bat"
    ico_path = base_dir / "app.ico"
    lnk_path = base_dir / "CrisDescarga.lnk"
    autorun_path = base_dir / "autorun.inf"

    # 1. Crear archivo autorun.inf para memorias USB
    autorun_content = (
        "[Autorun]\n"
        "Icon=app.ico\n"
        "Label=CrisDescarga\n"
        "Open=Iniciar-Aplicacion-web.bat\n"
        "Action=Iniciar CrisDescarga\n"
    )
    autorun_path.write_text(autorun_content, encoding="utf-8")
    print(f"[OK] Creado autorun.inf en: {autorun_path}")

    # 2. Crear Acceso Directo de Windows (.lnk) con PowerShell
    ps_cmd = f"""
    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut('{str(lnk_path)}')
    $Shortcut.TargetPath = '{str(bat_path)}'
    $Shortcut.WorkingDirectory = '{str(base_dir)}'
    $Shortcut.IconLocation = '{str(ico_path)}, 0'
    $Shortcut.Description = 'CrisDescarga — Descargador de Música de Alta Fidelidad'
    $Shortcut.Save()
    """

    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True)
        print(f"[OK] Creado acceso directo con icono en: {lnk_path}")
    except Exception as e:
        print(f"[Error creando acceso directo .lnk]: {e}")

if __name__ == "__main__":
    create_windows_shortcut()
