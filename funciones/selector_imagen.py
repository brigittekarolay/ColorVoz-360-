"""Diálogo para elegir un píxel de una fotografía o captura importada."""
from pathlib import Path
from PIL import Image, ImageOps
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout


class ImageClickLabel(QLabel):
    def __init__(self, pil_image, callback, parent=None):
        super().__init__(parent)
        self.pil_image = pil_image.convert("RGB")
        self.callback = callback
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(560, 360)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._pixmap = None
        self._display_rect = None
        self.set_image()

    def set_image(self):
        w,h = self.pil_image.size
        qimage = QImage(self.pil_image.tobytes(), w, h, w*3, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimage)
        scaled = pix.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._pixmap = scaled
        self.setPixmap(scaled)
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        self._display_rect = (x, y, scaled.width(), scaled.height())

    def resizeEvent(self, event):
        self.set_image()
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        if not self._display_rect or event.button() != Qt.MouseButton.LeftButton:
            return
        ox, oy, dw, dh = self._display_rect
        x = event.position().x() - ox
        y = event.position().y() - oy
        if 0 <= x < dw and 0 <= y < dh:
            px = min(self.pil_image.width - 1, int(x * self.pil_image.width / dw))
            py = min(self.pil_image.height - 1, int(y * self.pil_image.height / dh))
            self.callback(self.pil_image.getpixel((px, py)))


class ImagePickerDialog(QDialog):
    def __init__(self, image_path, callback, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ColorVoz · Seleccionar color de imagen")
        self.resize(900, 650)
        image = ImageOps.exif_transpose(Image.open(str(Path(image_path)))).convert("RGB")
        root = QVBoxLayout(self)
        title = QLabel("Haz clic sobre el punto cuyo color deseas identificar")
        title.setStyleSheet("font-size:16px;font-weight:700;padding:8px;")
        root.addWidget(title)
        self.preview = ImageClickLabel(image, self._selected, self)
        self.callback = callback
        root.addWidget(self.preview, 1)
        bottom = QHBoxLayout()
        hint = QLabel("El valor HEX/RGB de la imagen es digital; el color que ves puede variar según tu pantalla.")
        hint.setWordWrap(True)
        cancel = QPushButton("Cerrar fotografía")
        cancel.clicked.connect(self.reject)
        bottom.addWidget(hint, 1); bottom.addWidget(cancel)
        root.addLayout(bottom)

    def _selected(self, rgb):
        self.callback(rgb)
        self.setWindowTitle(f"ColorVoz · RGB {rgb} · selecciona otro punto o cierra")
