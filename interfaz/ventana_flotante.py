"""Panel flotante lateral de consulta rápida, siempre visible si el usuario lo desea."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame


class FloatingColorWindow(QWidget):
    request_picker = Signal()
    request_speak = Signal()
    request_main = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("ColorVoz · Asistente rápido")
        self.setFixedWidth(330)
        self.setMinimumHeight(320)
        self.setAccessibleName("Panel flotante de ColorVoz 360 PRO")
        self.setStyleSheet("""
            QWidget { background:#000000; color:#F7F2F5; }
            QFrame#panel { background:#111111; border:1px solid #333333; border-radius:17px; }
            QLabel#eyebrow { color:#56E4D4; font-size:10px; font-weight:800; letter-spacing:1.5px; }
            QLabel#name { color:#FFF8FC; font-size:20px; font-weight:800; }
            QLabel#hex { color:#56E4D4; font-family:Consolas; font-size:13px; }
            QLabel#hint { color:#B9ACBD; font-size:11px; }
            QPushButton { background:#202020; color:#F8F1F6; border:1px solid #333333; border-radius:9px; padding:9px; font-weight:650; }
            QPushButton:hover { background:#303030; }
            QPushButton#primary { background:#2859D9; border-color:#3568EB; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        panel = QFrame(); panel.setObjectName("panel")
        box = QVBoxLayout(panel); box.setContentsMargins(15, 14, 15, 14); box.setSpacing(10)
        top = QHBoxLayout()
        title = QLabel("COLORVOZ 360 PRO"); title.setObjectName("eyebrow")
        close = QPushButton("×"); close.setFixedSize(28, 26); close.setAccessibleName("Ocultar panel flotante")
        close.clicked.connect(self.hide)
        top.addWidget(title); top.addStretch(); top.addWidget(close)
        box.addLayout(top)
        row = QHBoxLayout()
        self.swatch = QLabel(); self.swatch.setFixedSize(58, 58)
        self.swatch.setStyleSheet("background:#202020;border:1px solid #555555;border-radius:12px;")
        info = QVBoxLayout()
        self.name_label = QLabel("Sin selección"); self.name_label.setObjectName("name")
        self.hex_label = QLabel("HEX: —"); self.hex_label.setObjectName("hex")
        info.addWidget(self.name_label); info.addWidget(self.hex_label); info.addStretch()
        row.addWidget(self.swatch); row.addLayout(info, 1)
        box.addLayout(row)
        self.hint = QLabel("Activa el selector o consulta el punto bajo el cursor.")
        self.hint.setObjectName("hint"); self.hint.setWordWrap(True)
        box.addWidget(self.hint)
        picker = QPushButton("⌖  Seleccionar color de pantalla"); picker.setObjectName("primary")
        picker.clicked.connect(self.request_picker.emit)
        speak = QPushButton("Escuchar color")
        speak.setAccessibleName("Escuchar color identificado"); speak.setObjectName("primary"); speak.clicked.connect(self.request_speak.emit)
        main = QPushButton("Abrir aplicación principal")
        main.clicked.connect(self.request_main.emit)
        box.addWidget(picker); box.addWidget(speak); box.addWidget(main)
        root.addWidget(panel)

    def set_color(self, name, hex_value, detail=""):
        self.name_label.setText(str(name).upper())
        self.hex_label.setText(f"HEX: {hex_value}")
        self.swatch.setStyleSheet(f"background:{hex_value};border:1px solid #555555;border-radius:12px;")
        if detail:
            self.hint.setText(detail)

    def show_at_side(self):
        screen = self.screen() or QGuiApplication.primaryScreen()
        if screen:
            area = screen.availableGeometry()
            self.move(area.right() - self.width() - 14, area.top() + 150)
        self.show(); self.raise_()
