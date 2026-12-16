"""Identificación aproximada de nombres de color y conversión RGB/HEX."""
from __future__ import annotations
from math import sqrt

PALETA = {
    "Rojo": (220, 45, 65), "Rojo oscuro": (139, 25, 43), "Coral": (255, 112, 95),
    "Rosa": (232, 117, 159), "Fucsia": (210, 55, 150), "Magenta": (190, 35, 145),
    "Vino": (128, 35, 75), "Guinda": (120, 25, 55), "Naranja": (240, 130, 45),
    "Durazno": (245, 180, 145), "Amarillo": (245, 210, 65), "Dorado": (190, 150, 65),
    "Beige": (220, 200, 165), "Marrón": (125, 80, 55), "Chocolate": (80, 48, 35),
    "Verde": (55, 150, 95), "Verde claro": (135, 190, 115), "Verde oliva": (125, 125, 55),
    "Esmeralda": (35, 145, 115), "Turquesa": (55, 185, 175), "Cian": (60, 190, 210),
    "Celeste": (105, 180, 225), "Azul": (45, 100, 190), "Azul marino": (30, 48, 100),
    "Índigo": (75, 65, 145), "Violeta": (125, 80, 185), "Lila": (175, 145, 205),
    "Lavanda": (195, 180, 220), "Blanco": (245, 245, 242), "Gris claro": (185, 188, 192),
    "Gris": (125, 130, 138), "Gris oscuro": (65, 68, 76), "Negro": (24, 25, 30),
}


def normalizar_rgb(rgb) -> tuple[int, int, int]:
    if rgb is None or len(rgb) < 3:
        raise ValueError("Se necesita un color RGB con tres componentes.")
    return tuple(max(0, min(255, int(round(float(v))))) for v in rgb[:3])


def color_hex(rgb) -> str:
    r, g, b = normalizar_rgb(rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def identificar_color(rgb) -> dict:
    """Devuelve una etiqueta aproximada; el RGB/HEX sí corresponde al valor medido."""
    r, g, b = normalizar_rgb(rgb)
    nombre = min(
        PALETA,
        key=lambda n: sqrt(sum((a - b_) ** 2 for a, b_ in zip((r, g, b), PALETA[n]))),
    )
    return {"nombre": nombre, "hex": color_hex((r, g, b)), "rgb": (r, g, b)}
