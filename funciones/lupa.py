"""Utilidad para ampliar una pequeña región de una imagen RGB."""
from PIL import Image


def ampliar_region(imagen, centro, radio=8, escala=8):
    if not isinstance(imagen, Image.Image):
        raise TypeError("imagen debe ser una instancia PIL.Image")
    x, y = centro
    crop = imagen.crop((max(0, x-radio), max(0, y-radio), min(imagen.width, x+radio+1), min(imagen.height, y+radio+1)))
    return crop.resize((crop.width * escala, crop.height * escala), Image.Resampling.NEAREST)
