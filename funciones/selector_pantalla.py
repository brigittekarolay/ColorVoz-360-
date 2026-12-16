"""Selector de píxeles de pantalla con lupa. ESC o clic derecho cancela.

El muestreo se hace sobre una captura tomada ANTES de mostrar el selector; así
no se lee el propio velo oscuro del selector. Las coordenadas se escalan entre
la geometría lógica de Qt y los píxeles físicos de MSS.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QRect, QPoint, Signal
from PySide6.QtGui import QGuiApplication, QPainter, QColor, QPen, QFont, QImage
from PySide6.QtWidgets import QWidget
from PIL import Image
import mss


class ScreenPickerOverlay(QWidget):
    closed = Signal()

    def __init__(self, callback, parent=None):
        super().__init__(parent)
        self.callback = callback
        self.sct = mss.mss()
        self.monitor = dict(self.sct.monitors[0])  # escritorio virtual completo
        shot = self.sct.grab(self.monitor)
        self.image = Image.frombytes("RGB", shot.size, shot.rgb)

        screens = QGuiApplication.screens()
        bounds = screens[0].geometry()
        for screen in screens[1:]:
            bounds = bounds.united(screen.geometry())
        self.logical_bounds = bounds

        self.setGeometry(bounds)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.current_pos = QPoint(100, 100)
        self.current_rgb = (80, 80, 80)
        self.sample_xy = (0, 0)
        self.show()
        self.activateWindow()
        self.raise_()
        self.setFocus()

    def _local_to_pixel(self, local_pos: QPoint) -> tuple[int, int]:
        # Mapea coordenadas Qt (lógicas) al bitmap MSS (físico).
        bx = self.logical_bounds.width()
        by = self.logical_bounds.height()
        if bx <= 0 or by <= 0:
            return 0, 0
        px = round(local_pos.x() * self.image.width / bx)
        py = round(local_pos.y() * self.image.height / by)
        return (
            max(0, min(self.image.width - 1, px)),
            max(0, min(self.image.height - 1, py)),
        )

    def _sample_local(self, local_pos: QPoint):
        x, y = self._local_to_pixel(local_pos)
        self.sample_xy = (x, y)
        return self.image.getpixel((x, y))

    def mouseMoveEvent(self, event):
        # Importante: no usar una variable global_pos inexistente.
        self.current_pos = event.position().toPoint()
        self.current_rgb = self._sample_local(self.current_pos)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            rgb = self._sample_local(event.position().toPoint())
            callback = self.callback
            self.close()
            if callback:
                callback(rgb)
        elif event.button() == Qt.MouseButton.RightButton:
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        try:
            self.sct.close()
        except Exception:
            pass
        self.closed.emit()
        super().closeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(8, 7, 14, 100))
        p = self.current_pos
        painter.setPen(QPen(QColor("#E4C58A"), 2))
        painter.drawLine(p.x() - 25, p.y(), p.x() + 25, p.y())
        painter.drawLine(p.x(), p.y() - 25, p.x(), p.y() + 25)

        card_x = min(max(12, p.x() + 28), max(12, self.width() - 280))
        card_y = min(max(58, p.y() + 28), max(58, self.height() - 112))
        card = QRect(card_x, card_y, 258, 82)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#211A2A"))
        painter.drawRoundedRect(card, 13, 13)
        swatch = QRect(card.x() + 13, card.y() + 17, 48, 48)
        painter.setBrush(QColor(*self.current_rgb))
        painter.drawRoundedRect(swatch, 9, 9)
        painter.setPen(QColor("#F9F4F8"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        painter.drawText(card.adjusted(74, 12, -8, -39), Qt.AlignmentFlag.AlignVCenter, "COLOR BAJO EL CURSOR")
        painter.setPen(QColor("#E4C58A"))
        painter.setFont(QFont("Consolas", 12))
        painter.drawText(card.adjusted(74, 40, -8, -10), Qt.AlignmentFlag.AlignVCenter,
                         "#{:02X}{:02X}{:02X}".format(*self.current_rgb))

        # Lupa de 15 x 15 píxeles, ampliados por vecino más cercano.
        try:
            sx, sy = self.sample_xy
            crop = self.image.crop((max(0, sx - 7), max(0, sy - 7),
                                    min(self.image.width, sx + 8), min(self.image.height, sy + 8)))
            crop = crop.resize((135, 135), Image.Resampling.NEAREST)
            raw = crop.tobytes("raw", "RGB")
            zoom = QImage(raw, crop.width, crop.height, crop.width * 3,
                          QImage.Format.Format_RGB888).copy()
            zoom_rect = QRect(max(12, self.width() - 158), 72, 135, 135)
            painter.drawImage(zoom_rect, zoom)
            painter.setPen(QPen(QColor("#E4C58A"), 2))
            painter.drawRect(zoom_rect)
            painter.drawLine(zoom_rect.center().x() - 9, zoom_rect.center().y(),
                             zoom_rect.center().x() + 9, zoom_rect.center().y())
            painter.drawLine(zoom_rect.center().x(), zoom_rect.center().y() - 9,
                             zoom_rect.center().x(), zoom_rect.center().y() + 9)
        except Exception:
            pass

        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(QRect(0, 16, self.width(), 32), Qt.AlignmentFlag.AlignHCenter,
                         "COLORVOZ 360 PRO  ·  CLIC PARA SELECCIONAR  ·  ESC PARA CANCELAR")
        painter.end()


def crear_selector_pantalla(parent=None, callback=None):
    """Fábrica compatible con la ventana principal."""
    if callback is None and callable(parent):
        callback, parent = parent, None
    if callback is None:
        raise ValueError("Se necesita una función callback para recibir el color seleccionado.")
    return ScreenPickerOverlay(callback, parent)


def selector_pantalla(callback, parent=None):
    return ScreenPickerOverlay(callback, parent)


def color_bajo_cursor():
    """Lee el píxel bajo el cursor del sistema; útil con teclado/Narrador."""
    from pynput.mouse import Controller
    pointer = Controller()
    x, y = pointer.position
    with mss.mss() as sct:
        monitors = sct.monitors[1:]
        for monitor in monitors:
            left, top = monitor["left"], monitor["top"]
            if left <= x < left + monitor["width"] and top <= y < top + monitor["height"]:
                shot = sct.grab({"left": int(x), "top": int(y), "width": 1, "height": 1})
                return tuple(shot.pixel(0, 0))
    raise RuntimeError("El cursor no está ubicado sobre una pantalla disponible.")
