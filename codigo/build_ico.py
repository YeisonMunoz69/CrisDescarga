#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para generar el archivo de icono Windows (.ico) multi-resolución
a partir del diseño vectorial oficial de CrisDescarga.
"""

from pathlib import Path
from PIL import Image, ImageDraw

def create_crisdescarga_icon(output_path: Path):
    """Crea un icono multi-resolución para Windows con el diseño de nube de descarga."""
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    images = []

    for width, height in sizes:
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Escalar coordenadas proporcionales
        scale = width / 256.0

        # Fondo sutil circular o transparente
        # Dibujar nube estilizada y flecha hacia abajo en rojo #FC0133
        color = (252, 1, 51, 255)
        
        # Nube: compuesta por círculos y rectángulo redondeado
        # Círculo central grande
        cx, cy = 128 * scale, 105 * scale
        r_center = 54 * scale
        draw.ellipse([cx - r_center, cy - r_center, cx + r_center, cy + r_center], fill=color)

        # Círculo izquierdo
        lx, ly = 80 * scale, 128 * scale
        r_left = 38 * scale
        draw.ellipse([lx - r_left, ly - r_left, lx + r_left, ly + r_left], fill=color)

        # Círculo derecho
        rx, ry = 176 * scale, 128 * scale
        r_right = 38 * scale
        draw.ellipse([rx - r_right, ry - r_right, rx + r_right, ry + r_right], fill=color)

        # Base de la nube
        draw.rounded_rectangle(
            [48 * scale, 120 * scale, 208 * scale, 166 * scale],
            radius=int(22 * scale),
            fill=color
        )

        # Flecha hacia abajo (blanca)
        white = (255, 255, 255, 255)
        
        # Tallo vertical de la flecha
        stem_w = 20 * scale
        stem_top = 110 * scale
        stem_bottom = 175 * scale
        draw.rounded_rectangle(
            [(128 - stem_w / 2) * scale, stem_top, (128 + stem_w / 2) * scale, stem_bottom],
            radius=int(4 * scale),
            fill=white
        )

        # Punta triangular de la flecha
        arrow_head = [
            ((128 - 42) * scale, 165 * scale),
            (128 * scale, 208 * scale),
            ((128 + 42) * scale, 165 * scale),
        ]
        draw.polygon(arrow_head, fill=white)

        # Barra base horizontal de la bandeja de descarga
        tray_y = 222 * scale
        tray_h = 14 * scale
        draw.rounded_rectangle(
            [68 * scale, tray_y, 188 * scale, tray_y + tray_h],
            radius=int(6 * scale),
            fill=white
        )

        images.append(img)

    # Guardar en formato ICO con todos los tamaños
    output_path.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(
        output_path,
        format="ICO",
        sizes=[(s[0], s[1]) for s in sizes],
        append_images=images[1:]
    )
    print(f"[OK] Icono generado exitosamente en: {output_path}")

if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    create_crisdescarga_icon(base / "app.ico")
    create_crisdescarga_icon(base / "static" / "favicon.ico")
