"""Evaluación de contraste según la fórmula de luminancia relativa WCAG."""


def _validar_hex(hex_color: str) -> str:
    value = str(hex_color).strip().lstrip("#")
    if len(value) != 6:
        raise ValueError("Usa un color HEX de seis dígitos, por ejemplo #2456A6.")
    try:
        int(value, 16)
    except ValueError as exc:
        raise ValueError("El color HEX contiene caracteres no válidos.") from exc
    return value


def _luminancia(hex_color: str) -> float:
    value = _validar_hex(hex_color)
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio_contraste(color1: str, color2: str) -> float:
    l1, l2 = sorted((_luminancia(color1), _luminancia(color2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def evaluar_contraste(color1: str, color2: str) -> dict:
    ratio = ratio_contraste(color1, color2)
    return {
        "ratio": ratio,
        "normal": ratio >= 4.5,
        "grande": ratio >= 3.0,
        "recomendacion": "Cumple 4.5:1 para texto normal" if ratio >= 4.5 else (
            "Cumple solo para texto grande (3:1)" if ratio >= 3.0 else "No alcanza 3:1; aumenta el contraste"
        ),
    }


def mejor_texto(hex_fondo: str) -> tuple[str, float]:
    blanco = ratio_contraste(hex_fondo, "#FFFFFF")
    negro = ratio_contraste(hex_fondo, "#111111")
    return ("#FFFFFF", blanco) if blanco >= negro else ("#111111", negro)
