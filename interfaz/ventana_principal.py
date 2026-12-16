from __future__ import annotations

import csv
import ast
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QFont, QImage, QPixmap, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QStackedWidget, QFrame, QGridLayout, QComboBox, QCheckBox, QSlider,
    QTableWidget, QTableWidgetItem, QMessageBox, QLineEdit, QHeaderView,
    QSizePolicy, QFileDialog, QProgressBar
)

from funciones.selector_pantalla import crear_selector_pantalla, color_bajo_cursor
from funciones.selector_imagen import ImagePickerDialog
from funciones.detector_camara import CameraController
from funciones.reconocimiento_color import identificar_color
from funciones.contraste import evaluar_contraste, mejor_texto
from servicios.configuracion import SettingsStore
from servicios.historial import HistoryStore
from servicios.voz import VoiceService
from interfaz.ventana_flotante import FloatingColorWindow
from interfaz.vision_studio import ColorWheel, VisionExercise
from PySide6.QtWidgets import QScrollArea
import colorsys


THEMES = {
    "Black Edition": {"bg":"#000000","sidebar":"#090909","panel":"#101010","panel2":"#171717","line":"#303030","text":"#F5F5F5","muted":"#B5B5B5","accent":"#2157C9","accent_hover":"#3568EB","gold":"#70EBD6","input":"#080808","selected":"#202020"},
    "Vision Studio": {"bg":"#0C0D17", "sidebar":"#121321", "panel":"#191B30", "panel2":"#242044", "line":"#414065", "text":"#F5F5FF", "muted":"#C2C3DC", "accent":"#6243D5", "accent_hover":"#795CEB", "gold":"#78E4DC", "input":"#121426", "selected":"#34305C"},
    "Ciruela y oro": {
        "bg": "#11101A", "sidebar": "#191522", "panel": "#1D1928", "panel2": "#261D30",
        "line": "#3B2D43", "text": "#F8F2F7", "muted": "#B3A5B8", "accent": "#96365E",
        "accent_hover": "#B34B74", "gold": "#E0C18A", "input": "#171420", "selected": "#42283E"
    },
    "Obsidiana y amatista": {
        "bg": "#10131D", "sidebar": "#171B29", "panel": "#1C2232", "panel2": "#252D42",
        "line": "#35445C", "text": "#F2F5FC", "muted": "#A9B6CC", "accent": "#6853B7",
        "accent_hover": "#806CD0", "gold": "#B9A6F4", "input": "#151B29", "selected": "#302C4B"
    },
    "Bosque y jade": {
        "bg": "#101815", "sidebar": "#17211D", "panel": "#1C2923", "panel2": "#24372E",
        "line": "#385448", "text": "#F0F8F2", "muted": "#AAC0B3", "accent": "#287A60",
        "accent_hover": "#369978", "gold": "#C9D89C", "input": "#142019", "selected": "#274A3B"
    },
    "Marfil y vino": {
        "bg": "#F3EEF0", "sidebar": "#E8DFE4", "panel": "#FFFFFF", "panel2": "#F6EAF0",
        "line": "#D8C8D0", "text": "#261A22", "muted": "#6D5E67", "accent": "#913454",
        "accent_hover": "#B1456B", "gold": "#9B7440", "input": "#FFFFFF", "selected": "#F1DCE5"
    },
}


class HotkeyBridge(QObject):
    pick = Signal()
    floating = Signal()
    cursor = Signal()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = SettingsStore()
        if not self.settings.get("elite_migrated", False):
            self.settings.set("theme", "Black Edition")
            self.settings.set("elite_migrated", True)
        if not self.settings.get("onyx_edition_migrated", False):
            self.settings.set("theme", "Black Edition")
            self.settings.set("onyx_edition_migrated", True)
        if not self.settings.get("final_migrated", False):
            self.settings.set("theme", "Black Edition")
            self.settings.set("final_migrated", True)
        self.history = HistoryStore()
        self.voice = VoiceService()
        self.camera = CameraController()
        self.camera_timer = QTimer(self)
        self.camera_timer.setInterval(60)
        self.camera_timer.timeout.connect(self.update_camera_frame)
        self.last_frame = None
        self.last_color = {"nombre": "Todavía no hay colores", "hex": "#202020", "rgb": (32, 32, 32)}
        self.last_source = "Inicio"
        self.last_history_id = None
        self.picker_window = None
        self.image_dialog = None
        self.floating = FloatingColorWindow()
        self.floating.request_picker.connect(self.start_screen_picker)
        self.floating.request_speak.connect(lambda: self.speak_last_color(force=True))
        self.floating.request_main.connect(self.show_main_window)
        self.hotkey_bridge = HotkeyBridge()
        self.hotkey_bridge.pick.connect(self.start_screen_picker)
        self.hotkey_bridge.floating.connect(self.toggle_floating)
        self.hotkey_bridge.cursor.connect(self.read_color_under_cursor)
        self.hotkey_listener = None

        self.setWindowTitle("ColorVoz 360 PRO · Asistente de accesibilidad cromática")
        self.setMinimumSize(1100, 720)
        self.resize(1450, 900)
        self._build_shell()
        self._build_pages()
        self._connect_hotkeys()
        self._populate_voices()
        self.apply_saved_settings()
        self.refresh_history()
        self.refresh_dashboard()

    # ---------------- Shell, navegación y estilos ----------------
    def _build_shell(self):
        root = QWidget(); root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)

        self.sidebar = QFrame(); self.sidebar.setObjectName("sidebar"); self.sidebar.setFixedWidth(230)
        side = QVBoxLayout(self.sidebar); side.setContentsMargins(19, 24, 19, 18); side.setSpacing(3)
        brand = QLabel("COLORVOZ 360"); brand.setObjectName("brand")
        tagline = QLabel("ULTIMATE  /  VISION LAB"); tagline.setObjectName("brandAccent")
        side.addWidget(brand); side.addWidget(tagline); side.addSpacing(8)
        group = QLabel("CENTRO DE ASISTENCIA"); group.setObjectName("sectionLabel"); side.addWidget(group)

        entries = [
            ("⌂   Inicio", 0), ("⌖   Selector de pantalla", 1), ("▣   Cámara", 2),
            ("▧   Fotografías", 3), ("▤   Mis colores", 4),
            ("◉   Contraste", 6), ("◎   Accesibilidad", 7), ("⚙   Preferencias", 8), ("◈   Evaluación visual", 9), ("◉   Simulador", 10),
        ]
        self.nav_buttons = []
        for label, index in entries:
            btn = QPushButton(label); btn.setObjectName("nav"); btn.setCheckable(True)
            btn.setMinimumHeight(34); btn.setAccessibleName(label.replace("   ", " "))
            btn.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            side.addWidget(btn); self.nav_buttons.append((index, btn))
        side.addStretch()

        hotkey_card = QFrame(); hotkey_card.setObjectName("cardAlt")
        hc = QVBoxLayout(hotkey_card); hc.setContentsMargins(13, 13, 13, 13); hc.setSpacing(6)
        lbl = QLabel("ACCESOS RÁPIDOS"); lbl.setObjectName("eyebrow")
        keys = QLabel("Ctrl + Alt + C  ·  Selector\nCtrl + Alt + V  ·  Panel flotante\nCtrl + Alt + R  ·  Leer cursor")
        keys.setObjectName("muted"); keys.setWordWrap(True)
        hc.addWidget(lbl); hc.addWidget(keys); side.addWidget(hotkey_card)
        version = QLabel("WINDOWS  ·  VERSIÓN DE ESCRITORIO")
        version.setObjectName("sectionLabel")
        side.addWidget(version)

        content = QWidget(); content.setObjectName("content")
        content_layout = QVBoxLayout(content); content_layout.setContentsMargins(20, 20, 20, 20); content_layout.setSpacing(12)
        header = QHBoxLayout()
        head_left = QVBoxLayout(); head_left.setSpacing(4)
        self.header_title = QLabel("Inicio"); self.header_title.setObjectName("pageTitle")
        self.header_subtitle = QLabel("Un apoyo claro para comprender los colores de tu entorno digital y físico.")
        self.header_subtitle.setObjectName("pageSubtitle"); self.header_subtitle.setWordWrap(True)
        head_left.addWidget(self.header_title); head_left.addWidget(self.header_subtitle)
        header.addLayout(head_left, 1)
        self.status_label = QLabel("●  LISTO"); self.status_label.setObjectName("status")
        self.float_button = QPushButton("▣  Panel flotante"); self.float_button.setObjectName("secondary")
        self.float_button.clicked.connect(self.toggle_floating)
        header.addWidget(self.status_label); header.addWidget(self.float_button)
        content_layout.addLayout(header)
        self.stack = QStackedWidget(); content_layout.addWidget(self.stack, 1)
        outer.addWidget(self.sidebar); outer.addWidget(content, 1)
        self.nav_buttons[0][1].setChecked(True)

    def _apply_stylesheet(self):
        t = THEMES.get(self.settings.get("theme", "Ciruela y oro"), THEMES["Ciruela y oro"])
        text_size = "14px" if self.settings.get("large_text", False) else "13px"
        self.setStyleSheet(f"""
            QFrame#studioHero {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #000000,stop:0.55 #101820,stop:1 #123D48); border:1px solid #344454; border-radius:18px; }}
            QScrollArea, QScrollArea > QWidget > QWidget {{ background:{t['bg']}; }}
            QWidget#assistantDock {{ background:{t['sidebar']}; border-left:1px solid {t['line']}; }}
            QTextEdit {{ background:{t['input']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:12px; padding:10px; }}
            QPushButton {{ background:{t['panel2']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:8px; padding:8px; }}
            QProgressBar {{ background:{t['panel2']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:6px; text-align:center; }}
            QProgressBar::chunk {{ background:{t['accent']}; border-radius:5px; }}
            QLabel {{ color:{t['text']}; }}
            QPushButton:hover {{ border-color:{t['gold']}; background:{t['selected']}; }}
            QPushButton:pressed, QPushButton#primary:pressed, QPushButton#secondary:pressed {{ background:#163D55; border:2px solid #70EBD6; padding-top:13px; padding-bottom:7px; }}
            QPushButton:focus {{ border:2px solid {t['gold']}; }}
            * {{ font-family:'Segoe UI Variable', 'Segoe UI'; font-size:{text_size}; }}
            QMainWindow, QWidget#root, QWidget#content {{ background:{t['bg']}; color:{t['text']}; }}
            QFrame#sidebar {{ background:{t['sidebar']}; border-right:1px solid {t['line']}; }}
            QLabel#brand {{ color:{t['text']}; font-size:20px; font-weight:600; letter-spacing:1.1px; }}
            QLabel#brandAccent {{ color:{t['gold']}; font-size:9px; font-weight:500; letter-spacing:1.6px; }}
            QLabel#sectionLabel {{ color:{t['muted']}; font-size:9px; font-weight:500; letter-spacing:1.4px; padding:10px 8px 4px; }}
            QPushButton#nav {{ text-align:left; background:transparent; border:0; color:{t['muted']}; padding:8px 11px; border-radius:10px; font-weight:500; }}
            QPushButton#nav:hover {{ background:{t['panel2']}; color:{t['text']}; }}
            QPushButton#nav:checked {{ background:{t['selected']}; color:{t['gold']}; border-left:3px solid {t['gold']}; }}
            QLabel#pageTitle {{ color:{t['text']}; font-size:27px; font-weight:500; }}
            QLabel#pageSubtitle, QLabel#muted {{ color:{t['muted']}; font-size:12px; }}
            QLabel#eyebrow {{ color:{t['gold']}; font-size:10px; font-weight:500; letter-spacing:1.5px; }}
            QLabel#status {{ color:{t['gold']}; font-size:10px; font-weight:500; padding:8px 12px; background:{t['panel']}; border:1px solid {t['line']}; border-radius:9px; }}
            QFrame#card {{ background:{t['panel']}; border:1px solid {t['line']}; border-radius:16px; }}
            QFrame#cardAlt {{ background:{t['panel2']}; border:1px solid {t['line']}; border-radius:8px; }}
            QLabel#cardTitle {{ color:{t['text']}; font-size:14px; font-weight:500; }}
            QLabel#metric {{ color:{t['text']}; font-size:23px; font-weight:500; }}
            QLabel#gold {{ color:{t['gold']}; font-weight:500; }}
            QPushButton#primary {{ background:{t['accent']}; color:white; border:1px solid {t['accent_hover']}; border-radius:10px; padding:11px 15px; font-weight:500; }}
            QPushButton#primary:hover {{ background:{t['accent_hover']}; }}
            QPushButton#secondary {{ background:{t['panel2']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:10px; padding:10px 14px; font-weight:600; }}
            QPushButton#secondary:hover {{ border-color:{t['gold']}; }}
            QPushButton#tiny {{ background:{t['panel2']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:8px; padding:7px 10px; }}
            QLineEdit, QComboBox {{ background:{t['input']}; color:{t['text']}; border:1px solid {t['line']}; border-radius:9px; padding:10px 11px; min-height:18px; selection-background-color:{t['accent']}; }}
            QComboBox QAbstractItemView {{ background:{t['panel']}; color:{t['text']}; selection-background-color:{t['accent']}; border:1px solid {t['line']}; }}
            QCheckBox {{ color:{t['text']}; spacing:9px; padding:5px 0; }}
            QSlider::groove:horizontal {{ height:5px; background:{t['line']}; border-radius:2px; }}
            QSlider::handle:horizontal {{ background:{t['gold']}; width:16px; margin:-6px 0; border-radius:8px; }}
            QTableWidget {{ background:{t['panel']}; alternate-background-color:{t['panel2']}; color:{t['text']}; gridline-color:{t['line']}; border:1px solid {t['line']}; border-radius:12px; selection-background-color:{t['selected']}; }}
            QHeaderView::section {{ background:{t['panel2']}; color:{t['gold']}; padding:10px; border:0; font-weight:500; }}
            QScrollBar:vertical {{ background:{t['bg']}; width:9px; margin:3px; }}
            QScrollBar::handle:vertical {{ background:{t['line']}; border-radius:4px; min-height:25px; }}
            QToolTip {{ background:{t['panel2']}; color:{t['text']}; border:1px solid {t['gold']}; padding:5px; }}
        """)

    def _page(self):
        page = QWidget(); layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(15)
        return page, layout

    def _card(self, title=None, subtitle=None, alt=False):
        frame = QFrame(); frame.setObjectName("cardAlt" if alt else "card")
        layout = QVBoxLayout(frame); layout.setContentsMargins(20, 18, 20, 19); layout.setSpacing(11)
        if title:
            label = QLabel(title); label.setObjectName("cardTitle"); layout.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle); sub.setObjectName("muted"); sub.setWordWrap(True); layout.addWidget(sub)
        return frame, layout

    def _build_pages(self):
        self._build_dashboard()
        self._build_screen_page()
        self._build_camera_page()
        self._build_image_page()
        self._build_history_page()
        self._build_assistant_page()
        self._build_contrast_page()
        self._build_accessibility_page()
        self._build_settings_page()
        self._build_vision_pages()
        self._wrap_pages()

    # ---------------- Inicio ----------------
    def _build_dashboard(self):
        page, layout = self._page()
        hero, hl = self._card(alt=True); hero.setObjectName("studioHero")
        row = QHBoxLayout(); left = QVBoxLayout()
        eyebrow=QLabel("VISION LAB  /  ACCESIBILIDAD DIGITAL"); eyebrow.setObjectName("eyebrow"); left.addWidget(eyebrow)
        headline=QLabel("El mundo, en color."); headline.setStyleSheet("font-size:48px;font-weight:700;"); headline.setWordWrap(True); left.addWidget(headline)
        desc=QLabel("Identifica, escucha y explora tu entorno digital y físico."); desc.setWordWrap(True); left.addWidget(desc)
        actions=QGridLayout()
        for i,(text,fn) in enumerate([("Seleccionar pantalla",self.start_screen_picker),("Importar fotografía",self.open_image_picker),("Abrir cámara",lambda:self.navigate(2)),("Evaluación visual",lambda:self.navigate(9))]):
            btn=QPushButton(text); btn.setObjectName("primary" if text.startswith("Seleccionar") else "secondary"); btn.clicked.connect(fn); actions.addWidget(btn,i//2,i%2)
        left.addLayout(actions)
        row.addLayout(left,2); self.wheel=ColorWheel(); self.wheel.selected.connect(lambda rgb:self.on_color_detected(rgb,"Rueda")); row.addWidget(self.wheel,1); hl.addLayout(row); layout.addWidget(hero)
        lab, ll=self._card("ESPECTRO CROMÁTICO", "Selecciona una muestra para identificarla y escucharla.")
        self.palette_row=QGridLayout(); self.palette_buttons=[]
        for i in range(8):
            btn=QPushButton(); btn.setMinimumHeight(52); self.palette_row.addWidget(btn,i//4,i%4); self.palette_buttons.append(btn)
            btn.clicked.connect(lambda _,j=i:self.on_color_detected(self.palette_values[j],"Paleta"))
        ll.addLayout(self.palette_row); layout.addWidget(lab)
        last, ll=self._card("ÚLTIMA IDENTIFICACIÓN")
        lr=QHBoxLayout(); self.dashboard_swatch=QFrame(); self.dashboard_swatch.setFixedSize(88,88); lr.addWidget(self.dashboard_swatch)
        col=QVBoxLayout(); self.dashboard_name=QLabel(); self.dashboard_name.setObjectName("metric"); self.dashboard_hex=QLabel(); self.dashboard_hex.setObjectName("gold"); self.dashboard_rgb=QLabel(); col.addWidget(self.dashboard_name); col.addWidget(self.dashboard_hex); col.addWidget(self.dashboard_rgb); lr.addLayout(col,1)
        actions=QHBoxLayout()
        for text,fn in [("Escuchar",lambda: self.speak_last_color(True)),("Copiar HEX",lambda:self.copy_last_value("hex")),("Favorito",self.mark_last_favorite)]:
            btn=QPushButton(text); btn.setObjectName("secondary"); btn.clicked.connect(fn); actions.addWidget(btn)
        ll.addLayout(lr); ll.addLayout(actions); layout.addWidget(last)
        quick=QGridLayout()
        for i,(text,idx) in enumerate([("Fotografías",3),("Mis colores",4),("Contraste",6),("Voz y temas",8),("Evaluación visual",9),("Simulador",10)]):
            btn=QPushButton(text); btn.setObjectName("secondary"); btn.setMinimumHeight(48); btn.clicked.connect(lambda _,j=idx:self.navigate(j)); quick.addWidget(btn,i//3,i%3)
        layout.addLayout(quick); layout.addStretch(); self.stack.addWidget(page)
        self._refresh_palette()

    def _refresh_palette(self):
        h, sat, v=colorsys.rgb_to_hsv(*(x/255 for x in self.last_color["rgb"]))
        self.palette_values=[tuple(round(x*255) for x in colorsys.hsv_to_rgb(h, min(.95,.12+i*.11),1-i*.095)) for i in range(8)]
        for btn,rgb in zip(self.palette_buttons,self.palette_values):
            hx=identificar_color(rgb)["hex"]; btn.setText(hx); btn.setAccessibleName("Muestra "+hx); fg=mejor_texto(hx)[0]; btn.setStyleSheet(f"background:{hx};color:{fg};border:1px solid #777;border-radius:9px;font-weight:600;")

    def _wrap_pages(self):
        pages=[self.stack.widget(i) for i in range(self.stack.count())]
        for page in pages: self.stack.removeWidget(page)
        for page in pages:
            scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame); scroll.setWidget(page); self.stack.addWidget(scroll)

    def _build_vision_pages(self):
        page,l=self._page(); card,cl=self._card("Laboratorio de percepción visual", "Protocolo educativo · 24 ejercicios · Desactiva filtros de pantalla. No apto para evaluar ceguera total.",True); cl.addWidget(VisionExercise()); l.addWidget(card); l.addStretch(); self.stack.addWidget(page)
        page,l=self._page(); card,cl=self._card("Simulación aproximada", "Compara muestras originales y transformadas. No representa exactamente la experiencia de una persona.",True)
        combo=QComboBox(); combo.addItems(["Protanopia","Deuteranopia","Tritanopia"]); cl.addWidget(combo)
        grid=QGridLayout(); cl.addLayout(grid); originals=[(220,50,60),(45,170,80),(240,200,50),(50,100,220),(160,75,190),(40,180,180)]; outputs=[]
        for i,rgb in enumerate(originals):
            hx=identificar_color(rgb)["hex"]; label=QLabel(hx); label.setMinimumHeight(55); label.setAlignment(Qt.AlignmentFlag.AlignCenter); label.setStyleSheet(f"background:{hx};color:{mejor_texto(hx)[0]};border-radius:8px;"); grid.addWidget(label,0,i); out=QLabel(); out.setMinimumHeight(55); out.setAlignment(Qt.AlignmentFlag.AlignCenter); grid.addWidget(out,1,i); outputs.append(out)
        def update():
            from funciones.simulacion import simular
            for rgb,out in zip(originals,outputs):
                hx=identificar_color(simular(rgb,combo.currentText()))["hex"]; out.setText(hx); out.setStyleSheet(f"background:{hx};color:{mejor_texto(hx)[0]};border-radius:8px;")
        combo.currentTextChanged.connect(lambda _:update()); update(); l.addWidget(card); l.addStretch(); self.stack.addWidget(page)

    # ---------------- Pantalla ----------------
    def _build_screen_page(self):
        page, layout = self._page()
        top, tl = self._card("Selector de pantalla con lupa", "Selecciona un punto de una página web, documento, fotografía o aplicación abierta en el escritorio.", True)
        actions = QHBoxLayout()
        pick = QPushButton("⌖  ACTIVAR SELECTOR"); pick.setObjectName("primary"); pick.setMinimumHeight(48); pick.clicked.connect(self.start_screen_picker)
        cursor = QPushButton("◖  Leer color bajo el cursor"); cursor.setObjectName("secondary"); cursor.clicked.connect(self.read_color_under_cursor)
        actions.addWidget(pick); actions.addWidget(cursor); actions.addStretch()
        tl.addLayout(actions)
        hints = QLabel("Ctrl + Alt + C: selector · Ctrl + Alt + R: leer punto bajo el cursor · ESC: cancelar")
        hints.setObjectName("muted"); tl.addWidget(hints); layout.addWidget(top)
        result, rl = self._card("RESULTADO DE PANTALLA")
        self.screen_result_swatch = QLabel(); self.screen_result_swatch.setFixedSize(112, 112)
        self.screen_result_swatch.setStyleSheet("background:#30283A;border-radius:16px;border:1px solid #80677E;")
        details = QVBoxLayout()
        self.screen_result_name = QLabel("Esperando selección"); self.screen_result_name.setStyleSheet("font-size:26px;font-weight:600;")
        self.screen_result_hex = QLabel("HEX: —"); self.screen_result_hex.setObjectName("gold")
        self.screen_result_rgb = QLabel("RGB: —"); self.screen_result_rgb.setObjectName("muted")
        details.addWidget(self.screen_result_name); details.addWidget(self.screen_result_hex); details.addWidget(self.screen_result_rgb); details.addStretch()
        rr = QHBoxLayout(); rr.addWidget(self.screen_result_swatch); rr.addLayout(details); rr.addStretch()
        rl.addLayout(rr)
        result_actions = QHBoxLayout()
        copy_hex = QPushButton("Copiar HEX"); copy_hex.setObjectName("tiny"); copy_hex.clicked.connect(lambda: self.copy_last_value("hex"))
        copy_rgb = QPushButton("Copiar RGB"); copy_rgb.setObjectName("tiny"); copy_rgb.clicked.connect(lambda: self.copy_last_value("rgb"))
        favorite = QPushButton("☆  Guardar en favoritos"); favorite.setObjectName("secondary"); favorite.clicked.connect(self.mark_last_favorite)
        result_actions.addWidget(copy_hex); result_actions.addWidget(copy_rgb); result_actions.addWidget(favorite); result_actions.addStretch()
        rl.addLayout(result_actions)
        note = QLabel("Para personas ciegas o con baja visión, la consulta bajo el cursor permite escuchar el píxel que se encuentra en la posición actual. El programa no interpreta por sí solo el significado de botones, texto o elementos de una página.")
        note.setObjectName("muted"); note.setWordWrap(True); rl.addWidget(note)
        layout.addWidget(result); layout.addStretch(); self.stack.addWidget(page)

    # ---------------- Cámara ----------------
    def _build_camera_page(self):
        page, layout = self._page()
        intro, il = self._card("Cámara y objetos del entorno", "Apunta hacia una prenda, objeto o documento. La muestra se toma de una pequeña zona central y es aproximada por la luz y la cámara.")
        controls = QHBoxLayout()
        self.camera_start_btn = QPushButton("▶  Iniciar cámara"); self.camera_start_btn.setObjectName("primary"); self.camera_start_btn.clicked.connect(self.start_camera)
        self.camera_stop_btn = QPushButton("■  Detener"); self.camera_stop_btn.setObjectName("secondary"); self.camera_stop_btn.clicked.connect(self.stop_camera)
        self.camera_analyze_btn = QPushButton("◎  Identificar zona central"); self.camera_analyze_btn.setObjectName("secondary"); self.camera_analyze_btn.clicked.connect(self.analyze_camera_color)
        controls.addWidget(self.camera_start_btn); controls.addWidget(self.camera_stop_btn); controls.addWidget(self.camera_analyze_btn); controls.addStretch()
        il.addLayout(controls); layout.addWidget(intro)
        row = QHBoxLayout()
        preview, pl = self._card("VISTA DE CÁMARA")
        self.camera_preview = QLabel("La cámara está detenida\n\nInicia la cámara para ver la imagen")
        self.camera_preview.setAlignment(Qt.AlignmentFlag.AlignCenter); self.camera_preview.setMinimumSize(580, 370)
        self.camera_preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_preview.setStyleSheet("background:#080808;color:#B5B5B5;border:1px dashed #454545;border-radius:13px;font-size:13px;")
        self.camera_preview.setAccessibleName("Vista previa de la cámara")
        pl.addWidget(self.camera_preview)
        result, rL = self._card("COLOR APROXIMADO")
        self.camera_swatch = QLabel(); self.camera_swatch.setFixedSize(88, 88); self.camera_swatch.setStyleSheet("background:#30283A;border-radius:14px;")
        self.camera_name = QLabel("Sin análisis"); self.camera_name.setStyleSheet("font-size:20px;font-weight:500;")
        self.camera_hex = QLabel("HEX: —"); self.camera_hex.setObjectName("gold")
        self.camera_rgb = QLabel("RGB: —"); self.camera_rgb.setObjectName("muted")
        say = QPushButton("◖  Escuchar"); say.setObjectName("secondary"); say.clicked.connect(self.speak_last_color)
        rL.addWidget(self.camera_swatch); rL.addWidget(self.camera_name); rL.addWidget(self.camera_hex); rL.addWidget(self.camera_rgb); rL.addWidget(say); rL.addStretch()
        row.addWidget(preview, 3); row.addWidget(result, 1); layout.addLayout(row, 1); self.stack.addWidget(page)

    # ---------------- Fotografías ----------------
    def _build_image_page(self):
        page, layout = self._page()
        intro, il = self._card("Analizar una fotografía o captura", "Importa una imagen y selecciona directamente el píxel que deseas consultar. Esta función es útil para prendas, mapas, gráficos y capturas de páginas.", True)
        btn = QPushButton("▧  Importar fotografía o captura"); btn.setObjectName("primary"); btn.clicked.connect(self.open_image_picker)
        il.addWidget(btn); layout.addWidget(intro)
        tip, tl = self._card("¿Qué puedes analizar?")
        rows = QLabel("• Fotografías y prendas\n• Capturas de pantalla y páginas web\n• Gráficos, mapas y documentos\n• Imágenes guardadas en PNG, JPG o BMP")
        rows.setObjectName("muted"); rows.setWordWrap(True); tl.addWidget(rows)
        layout.addWidget(tip); layout.addStretch(); self.stack.addWidget(page)

    # ---------------- Historial ----------------
    def _build_history_page(self):
        page, layout = self._page()
        card, cl = self._card("Biblioteca personal de colores", "Busca, vuelve a escuchar, marca favoritos y exporta tus identificaciones.")
        tools = QHBoxLayout()
        self.history_search = QLineEdit(); self.history_search.setPlaceholderText("Buscar por nombre, HEX u origen...")
        self.history_search.textChanged.connect(lambda _text: self.refresh_history(False))
        all_btn = QPushButton("Todos"); all_btn.setObjectName("secondary"); all_btn.clicked.connect(lambda: self.refresh_history(False))
        fav_btn = QPushButton("★ Favoritos"); fav_btn.setObjectName("secondary"); fav_btn.clicked.connect(lambda: self.refresh_history(True))
        export = QPushButton("⇩ Exportar CSV"); export.setObjectName("tiny"); export.clicked.connect(self.export_history)
        delete = QPushButton("Eliminar seleccionado"); delete.setObjectName("tiny"); delete.clicked.connect(self.delete_selected_history)
        tools.addWidget(self.history_search, 2); tools.addWidget(all_btn); tools.addWidget(fav_btn); tools.addStretch(); tools.addWidget(delete); tools.addWidget(export)
        self.history_table = QTableWidget(0, 7)
        self.history_table.setHorizontalHeaderLabels(["ID", "FECHA", "ORIGEN", "COLOR", "HEX", "RGB", "★"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.cellDoubleClicked.connect(self.toggle_history_favorite)
        self.history_table.setMinimumHeight(430)
        cl.addLayout(tools); cl.addWidget(self.history_table); layout.addWidget(card); self.stack.addWidget(page)

    # ---------------- Asistente de contexto ----------------
    def _build_assistant_page(self):
        # Reserva interna para mantener los índices de navegación existentes.
        self.stack.addWidget(QWidget())

    def _build_contrast_page(self):
        page, layout = self._page()
        card, cl = self._card("Laboratorio de contraste", "Compara dos colores HEX y comprueba si la combinación facilita la lectura según criterios WCAG.", True)
        fields = QHBoxLayout()
        self.contrast_first = QLineEdit("#2456A6"); self.contrast_first.setPlaceholderText("Color de fondo · #RRGGBB")
        self.contrast_second = QLineEdit("#FFFFFF"); self.contrast_second.setPlaceholderText("Color de texto · #RRGGBB")
        fields.addWidget(self.contrast_first); fields.addWidget(self.contrast_second)
        btn = QPushButton("Evaluar combinación"); btn.setObjectName("primary"); btn.clicked.connect(self.check_contrast)
        cl.addLayout(fields); cl.addWidget(btn, 0, Qt.AlignmentFlag.AlignLeft); layout.addWidget(card)
        preview, pl = self._card("VISTA PREVIA DE LA COMBINACIÓN")
        self.contrast_preview = QLabel("ColorVoz 360 PRO · Texto de ejemplo")
        self.contrast_preview.setAlignment(Qt.AlignmentFlag.AlignCenter); self.contrast_preview.setMinimumHeight(115)
        self.contrast_preview.setStyleSheet("background:#2456A6;color:#FFFFFF;border-radius:14px;font-size:19px;font-weight:500;")
        self.contrast_result = QLabel("Introduce dos colores HEX y evalúa la combinación.")
        self.contrast_result.setObjectName("muted"); self.contrast_result.setWordWrap(True)
        pl.addWidget(self.contrast_preview); pl.addWidget(self.contrast_result); layout.addWidget(preview); layout.addStretch()
        self.stack.addWidget(page)

    # ---------------- Accesibilidad ----------------
    def _build_accessibility_page(self):
        page, layout = self._page()
        profile, pl = self._card("Perfil de percepción cromática", "El perfil permite personalizar la ayuda y las recomendaciones. No diagnostica ni corrige el daltonismo.", True)
        pl.addWidget(QLabel("Selecciona el perfil que deseas tener en cuenta"))
        self.profile_combo = QComboBox(); self.profile_combo.addItems(["Sin perfil", "Protanopia", "Deuteranopia", "Tritanopia"])
        pl.addWidget(self.profile_combo); layout.addWidget(profile)

        support, sl = self._card("Asistencia para baja visión y ceguera", "Usa la voz, el teclado y el cursor para consultar el color de un punto de la pantalla.")
        self.accessible_mode_check = QCheckBox("Activar modo de lectura prioritaria (hablar siempre al identificar)")
        self.large_text_check = QCheckBox("Aumentar tamaño de texto en la aplicación")
        self.high_contrast_check = QCheckBox("Usar tema de alto contraste (Marfil y vino)")
        sl.addWidget(self.accessible_mode_check); sl.addWidget(self.large_text_check); sl.addWidget(self.high_contrast_check)
        keys = QLabel("Atajos globales:\nCtrl + Alt + C: activar selector con lupa.\nCtrl + Alt + R: leer el color bajo el cursor.\nCtrl + Alt + V: mostrar u ocultar el panel flotante.\n\nTambién puedes usar Tab, Shift + Tab, Enter y las flechas para recorrer controles.")
        keys.setObjectName("muted"); keys.setWordWrap(True); sl.addWidget(keys)
        cursor_btn = QPushButton("◖  Consultar ahora el color bajo el cursor"); cursor_btn.setObjectName("primary"); cursor_btn.clicked.connect(self.read_color_under_cursor)
        sl.addWidget(cursor_btn); layout.addWidget(support)

        disclaimer, dl = self._card("Límite importante para usuarios ciegos")
        msg = QLabel("La lectura del píxel informa el color situado bajo el puntero, pero no reconoce automáticamente el significado de los botones, las palabras o los objetos de otras aplicaciones. Para navegar por interfaces se recomienda utilizar también Narrador de Windows u otro lector de pantalla.")
        msg.setWordWrap(True); msg.setObjectName("muted"); dl.addWidget(msg); layout.addWidget(disclaimer); layout.addStretch()
        self.stack.addWidget(page)

    # ---------------- Preferencias ----------------
    def _build_settings_page(self):
        page, layout = self._page()
        theme, tl = self._card("Apariencia de la aplicación", "Cambia el ambiente visual de ColorVoz sin alterar tus datos.", True)
        tl.addWidget(QLabel("TEMA VISUAL"))
        self.theme_combo = QComboBox(); self.theme_combo.addItems(list(THEMES.keys()))
        tl.addWidget(self.theme_combo); layout.addWidget(theme)

        voice, vl = self._card("Voz y lectura", "Elige una voz instalada en Windows y decide cuánta información quieres escuchar.")
        voice_grid = QGridLayout(); voice_grid.setHorizontalSpacing(15); voice_grid.setVerticalSpacing(10)
        self.voice_gender_combo = QComboBox(); self.voice_gender_combo.addItems(["Automática", "Femenina", "Masculina"])
        self.voice_combo = QComboBox()
        self.voice_detail_combo = QComboBox(); self.voice_detail_combo.addItems(["Solo nombre", "Nombre + HEX", "Nombre + HEX + RGB"])
        self.voice_auto_check = QCheckBox("Leer automáticamente cada color identificado")
        self.voice_rate_slider = QSlider(Qt.Orientation.Horizontal); self.voice_rate_slider.setRange(110, 220); self.voice_rate_slider.setValue(165)
        self.voice_rate_value = QLabel("165 palabras/min aprox."); self.voice_rate_slider.valueChanged.connect(lambda v: self.voice_rate_value.setText(f"{v} palabras/min aprox."))
        voice_grid.addWidget(QLabel("Preferencia de voz"), 0, 0); voice_grid.addWidget(self.voice_gender_combo, 0, 1)
        voice_grid.addWidget(QLabel("Voz instalada"), 1, 0); voice_grid.addWidget(self.voice_combo, 1, 1)
        voice_grid.addWidget(QLabel("Contenido hablado"), 2, 0); voice_grid.addWidget(self.voice_detail_combo, 2, 1)
        voice_grid.addWidget(QLabel("Velocidad de lectura"), 3, 0); voice_grid.addWidget(self.voice_rate_slider, 3, 1)
        voice_grid.addWidget(self.voice_rate_value, 4, 1)
        vl.addLayout(voice_grid); vl.addWidget(self.voice_auto_check)
        actions = QHBoxLayout()
        test = QPushButton("◖  Probar voz seleccionada"); test.setObjectName("secondary"); test.clicked.connect(self.test_voice)
        refresh = QPushButton("↻  Volver a detectar voces"); refresh.setObjectName("tiny"); refresh.clicked.connect(self._populate_voices)
        actions.addWidget(test); actions.addWidget(refresh); actions.addStretch(); vl.addLayout(actions)
        self.voice_help = QLabel("Las opciones masculina y femenina dependen de las voces instaladas en Windows. Si no aparece una, instala una voz adicional en Configuración > Hora e idioma > Voz.")
        self.voice_help.setObjectName("muted"); self.voice_help.setWordWrap(True); vl.addWidget(self.voice_help)
        layout.addWidget(voice)

        panel, pL = self._card("Acceso rápido")
        self.floating_enabled_check = QCheckBox("Permitir el panel flotante siempre visible")
        show_float = QPushButton("Mostrar panel flotante ahora"); show_float.setObjectName("primary"); show_float.clicked.connect(self.show_floating)
        pL.addWidget(self.floating_enabled_check); pL.addWidget(show_float, 0, Qt.AlignmentFlag.AlignLeft); layout.addWidget(panel)
        save = QPushButton("Guardar todas las preferencias"); save.setObjectName("primary"); save.clicked.connect(self.save_settings)
        layout.addWidget(save, 0, Qt.AlignmentFlag.AlignLeft); layout.addStretch()
        self.stack.addWidget(page)

    # ---------------- Navegación ----------------
    def navigate(self, index):
        self.stack.setCurrentIndex(index)
        for i, button in self.nav_buttons:
            button.setChecked(i == index)
        titles = [
            ("Inicio", "Tu centro de control para identificar y consultar colores."),
            ("Selector de pantalla", "Selecciona píxeles en otras ventanas y escucha el resultado."),
            ("Cámara", "Identifica colores aproximados de objetos físicos."),
            ("Fotografías", "Selecciona colores dentro de imágenes y capturas guardadas."),
            ("Mis colores", "Historial, favoritos y exportación de resultados."),
            ("Gemini AI", "Conversación especializada en color, imágenes y accesibilidad."),
            ("Contraste", "Comprueba la legibilidad de combinaciones de colores."),
            ("Accesibilidad", "Configura perfiles y consultas por teclado y voz."),
            ("Preferencias", "Personaliza la apariencia, la voz y el panel flotante."),
            ("Evaluación visual", "Ejercicio educativo, no diagnóstico clínico."),
            ("Simulador", "Explora aproximaciones de percepción cromática."),
        ]
        self.header_title.setText(titles[index][0]); self.header_subtitle.setText(titles[index][1])
        if index == 4:
            self.refresh_history()

    # ---------------- Hotkeys ----------------
    def _connect_hotkeys(self):
        try:
            from pynput import keyboard
            hotkeys = {
                "<ctrl>+<alt>+c": lambda: self.hotkey_bridge.pick.emit(),
                "<ctrl>+<alt>+v": lambda: self.hotkey_bridge.floating.emit(),
                "<ctrl>+<alt>+r": lambda: self.hotkey_bridge.cursor.emit(),
            }
            self.hotkey_listener = keyboard.GlobalHotKeys(hotkeys)
            self.hotkey_listener.start()
        except Exception as exc:
            self.status_label.setText("●  ATAJOS NO DISPONIBLES")
            self.status_label.setToolTip(str(exc))

    # ---------------- Reconocimiento y presentación ----------------
    def start_screen_picker(self):
        try:
            from PySide6.QtWidgets import QApplication
            was_floating = self.floating.isVisible()
            self.floating.hide()
            self.hide()  # evita que la ventana principal quede en la captura
            QApplication.processEvents()
            self.picker_window = crear_selector_pantalla(callback=lambda rgb: self.on_color_detected(rgb, "Pantalla"))
            self.picker_window.closed.connect(self.show_floating if was_floating else self.showNormal)
        except Exception as exc:
            self.showNormal()
            if was_floating: self.show_floating()
            QMessageBox.warning(self, "Selector de pantalla", f"No se pudo activar el selector:\n{exc}")

    def read_color_under_cursor(self):
        try:
            rgb = color_bajo_cursor()
            self.on_color_detected(rgb, "Cursor")
            if not (self.settings.get("auto_speak", True) or self.settings.get("accessible_mode", False)):
                self.speak_last_color(force=True)
        except Exception as exc:
            QMessageBox.warning(self, "Consulta bajo el cursor", f"No se pudo leer el píxel:\n{exc}")

    def on_color_detected(self, rgb, source):
        color = identificar_color(rgb)
        self.last_color = color; self.last_source = source
        try:
            self.last_history_id = self.history.add(source, color["nombre"], color["hex"], color["rgb"])
        except Exception:
            self.last_history_id = None
        self._update_color_views(color, source)
        self.refresh_dashboard()
        self.refresh_history()
        self.floating.set_color(color["nombre"], color["hex"], f"Origen: {source}")
        if self.settings.get("auto_speak", True) or self.settings.get("accessible_mode", False):
            self.speak_last_color()

    def _update_color_views(self, color, source):
        swatch_style = f"background:{color['hex']};border:1px solid #92748E;border-radius:15px;"
        if hasattr(self, "screen_result_swatch"):
            self.screen_result_swatch.setStyleSheet(swatch_style)
            self.screen_result_name.setText(color["nombre"].upper())
            self.screen_result_hex.setText(f"HEX: {color['hex']}")
            self.screen_result_rgb.setText(f"RGB: {color['rgb']}  ·  Origen: {source}")
        if hasattr(self, "camera_swatch"):
            self.camera_swatch.setStyleSheet(swatch_style)
            self.camera_name.setText(color["nombre"].upper())
            self.camera_hex.setText(f"HEX: {color['hex']}")
            self.camera_rgb.setText(f"RGB: {color['rgb']}  ·  Origen: {source}")

    def copy_last_value(self, kind="hex"):
        from PySide6.QtWidgets import QApplication
        if kind == "rgb":
            value = ", ".join(str(v) for v in self.last_color["rgb"])
        else:
            value = self.last_color["hex"]
        QApplication.clipboard().setText(value)
        self.status_label.setText(f"●  {kind.upper()} COPIADO")

    def mark_last_favorite(self):
        if not self.last_history_id:
            QMessageBox.information(self, "Favoritos", "Primero identifica un color.")
            return
        self.history.toggle_favorite(self.last_history_id)
        self.refresh_history()
        QMessageBox.information(self, "Favoritos", "Se actualizó el estado de favorito del último color.")

    def refresh_dashboard(self):
        if hasattr(self, "dashboard_swatch"):
            self.dashboard_swatch.setStyleSheet(
                f"background:{self.last_color['hex']};border-radius:15px;border:1px solid #80677E;"
            )
            self.dashboard_name.setText(self.last_color["nombre"].upper())
            self.dashboard_hex.setText(f"HEX: {self.last_color['hex']}  ·  {self.last_source}")
            self.dashboard_rgb.setText(f"RGB: {self.last_color['rgb']}")
            self._refresh_palette()

    def spoken_text(self):
        name = self.last_color["nombre"]
        hex_value = self.last_color["hex"]
        rgb = self.last_color["rgb"]
        detail = self.settings.get("speech_detail", "Nombre + HEX")
        if detail == "Solo nombre":
            text = name
        elif detail == "Nombre + HEX + RGB":
            text = f"{name}. Código hexadecimal {hex_value}. Valores RGB {rgb[0]}, {rgb[1]}, {rgb[2]}"
        else:
            text = f"{name}. Código hexadecimal {hex_value}"
        if self.last_source == "Cámara":
            text = "Color aproximado por cámara. " + text
        return text

    def speak_last_color(self, force=False):
        gender = self.settings.get("voice_gender", "Automática")
        voice_id = self.settings.get("voice_id", "")
        rate = self.settings.get("voice_rate", 165)
        ok, message = self.voice.speak(self.spoken_text(), gender, voice_id, rate)
        if not ok:
            self.status_label.setText("Voz: " + message)

    # ---------------- Cámara ----------------
    def start_camera(self):
        if not self.camera.start():
            QMessageBox.warning(self, "Cámara", "No se pudo abrir la cámara. Comprueba que esté conectada y que Windows permita su uso.")
            return
        self.camera_timer.start()

    def update_camera_frame(self):
        frame = self.camera.read()
        if frame is None:
            return
        self.last_frame = frame
        h, w, channels = frame.shape
        image = QImage(frame.data, w, h, channels * w, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(image).scaled(
            self.camera_preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.camera_preview.setPixmap(pix)

    def analyze_camera_color(self):
        if self.last_frame is None:
            QMessageBox.information(self, "Cámara", "Primero inicia la cámara.")
            return
        rgb = self.camera.average_center_color(self.last_frame)
        if rgb:
            self.on_color_detected(rgb, "Cámara")

    def stop_camera(self):
        self.camera_timer.stop(); self.camera.stop(); self.last_frame = None
        if hasattr(self, "camera_preview"):
            self.camera_preview.setPixmap(QPixmap())
            self.camera_preview.setText("La cámara está detenida\n\nInicia la cámara para ver la imagen")

    # ---------------- Imágenes ----------------
    def open_image_picker(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar fotografía o captura", "",
            "Imágenes (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if not path:
            return
        try:
            self.image_dialog = ImagePickerDialog(path, lambda rgb: self.on_color_detected(rgb, "Imagen"), self)
            self.image_dialog.exec()
        except Exception as exc:
            QMessageBox.warning(self, "Imagen", f"No se pudo abrir la imagen:\n{exc}")

    # ---------------- Historial ----------------
    def refresh_history(self, favorites_only=False):
        if not hasattr(self, "history_table"):
            return
        try:
            rows = self.history.list(favorites_only=favorites_only)
            query = self.history_search.text().strip().lower() if hasattr(self, "history_search") else ""
            if query:
                rows = [r for r in rows if query in " ".join(map(str, r)).lower()]
            self.history_table.setRowCount(0)
            for rowdata in rows:
                row = self.history_table.rowCount(); self.history_table.insertRow(row)
                values = [rowdata[0], rowdata[1], rowdata[2], rowdata[3], rowdata[4], rowdata[5], "★" if rowdata[6] else "☆"]
                for col, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    if col == 0:
                        item.setData(Qt.ItemDataRole.UserRole, rowdata[0])
                    self.history_table.setItem(row, col, item)
        except Exception as exc:
            self.status_label.setToolTip(str(exc))

    def toggle_history_favorite(self, row, column):
        item = self.history_table.item(row, 0)
        if item:
            color_id = item.data(Qt.ItemDataRole.UserRole)
            self.history.toggle_favorite(color_id); self.refresh_history()

    def delete_selected_history(self):
        row = self.history_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Historial", "Selecciona una fila para eliminarla.")
            return
        item = self.history_table.item(row, 0)
        if item:
            self.history.delete(item.data(Qt.ItemDataRole.UserRole)); self.refresh_history()

    def export_history(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar historial", "ColorVoz_historial.csv", "CSV (*.csv)")
        if not path:
            return
        rows = self.history.list()
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle, delimiter=";")
                writer.writerow(["ID", "Fecha", "Origen", "Color", "HEX", "RGB", "Favorito"])
                writer.writerows(rows)
            QMessageBox.information(self, "Historial", "Historial exportado correctamente.")
        except OSError as exc:
            QMessageBox.warning(self, "Historial", str(exc))

    # ---------------- Asistente ----------------
    # ---------------- Contraste ----------------
    def check_contrast(self):
        first = self.contrast_first.text().strip()
        second = self.contrast_second.text().strip()
        try:
            result = evaluar_contraste(first, second)
            recommendation = mejor_texto(first)
            self.contrast_preview.setStyleSheet(
                f"background:{first};color:{second};border-radius:14px;font-size:19px;font-weight:500;padding:15px;"
            )
            self.contrast_preview.setText("Vista previa del texto")
            self.contrast_result.setText(
                f"Relación de contraste: {result['ratio']:.2f}:1\n"
                f"Texto normal (4.5:1): {'Cumple' if result['normal'] else 'No cumple'}\n"
                f"Texto grande (3:1): {'Cumple' if result['grande'] else 'No cumple'}\n"
                f"Recomendación: {result['recomendacion']}. Para el fondo {first}, el texto con mejor contraste es {recommendation[0]} ({recommendation[1]:.2f}:1)."
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Contraste", str(exc))

    # ---------------- Preferencias y tema ----------------
    def _populate_voices(self):
        if not hasattr(self, "voice_combo"):
            return
        current_id = self.voice_combo.currentData() if self.voice_combo.count() else self.settings.get("voice_id", "")
        self.voice_combo.clear()
        voices = self.voice.available_voices()
        if not voices:
            self.voice_combo.addItem("No se detectaron voces instaladas", "")
            self.voice_combo.setEnabled(False)
            self.voice_help.setText("No se detectó una voz SAPI5. Instala una voz de texto a voz en Windows y pulsa 'Volver a detectar voces'.")
            return
        self.voice_combo.setEnabled(True)
        self.voice_combo.addItem("Usar voz según preferencia femenina/masculina", "")
        for voice in voices:
            label = f"{voice['name']} · {voice['gender']}"
            self.voice_combo.addItem(label, voice["id"])
        idx = self.voice_combo.findData(current_id)
        if idx >= 0:
            self.voice_combo.setCurrentIndex(idx)
        self.voice_help.setText(
            f"Voces detectadas: {len(voices)}. La etiqueta de género se infiere del nombre de la voz cuando es posible; revisa la prueba de voz antes de elegirla."
        )

    def apply_saved_settings(self):
        self.theme_combo.setCurrentText(self.settings.get("theme", "Ciruela y oro"))
        self.voice_gender_combo.setCurrentText(self.settings.get("voice_gender", "Automática"))
        self.voice_detail_combo.setCurrentText(self.settings.get("speech_detail", "Nombre + HEX"))
        self.voice_rate_slider.setValue(int(self.settings.get("voice_rate", 165)))
        self.voice_auto_check.setChecked(bool(self.settings.get("auto_speak", True)))
        self.floating_enabled_check.setChecked(bool(self.settings.get("floating_enabled", True)))
        self.profile_combo.setCurrentText(self.settings.get("profile", "Sin perfil"))
        self.accessible_mode_check.setChecked(bool(self.settings.get("accessible_mode", False)))
        self.large_text_check.setChecked(bool(self.settings.get("large_text", False)))
        self.high_contrast_check.setChecked(bool(self.settings.get("high_contrast", False)))
        self._apply_stylesheet()
        if self.settings.get("floating_enabled", True):
            self.floating.set_color(self.last_color["nombre"], self.last_color["hex"])

    def save_settings(self):
        theme = self.theme_combo.currentText()
        if self.high_contrast_check.isChecked():
            theme = "Marfil y vino"
        self.settings.set("theme", theme)
        self.settings.set("voice_gender", self.voice_gender_combo.currentText())
        self.settings.set("voice_id", self.voice_combo.currentData() or "")
        self.settings.set("voice_rate", self.voice_rate_slider.value())
        self.settings.set("speech_detail", self.voice_detail_combo.currentText())
        self.settings.set("auto_speak", self.voice_auto_check.isChecked())
        self.settings.set("floating_enabled", self.floating_enabled_check.isChecked())
        self.settings.set("profile", self.profile_combo.currentText())
        self.settings.set("accessible_mode", self.accessible_mode_check.isChecked())
        self.settings.set("large_text", self.large_text_check.isChecked())
        self.settings.set("high_contrast", self.high_contrast_check.isChecked())
        self._apply_stylesheet()
        if self.floating_enabled_check.isChecked():
            self.show_floating()
        else:
            self.floating.hide()
        QMessageBox.information(self, "Preferencias", "Tus preferencias se guardaron correctamente.")

    def test_voice(self):
        voice_id = self.voice_combo.currentData() or ""
        ok, message = self.voice.speak(
            "Hola. Esta es la voz seleccionada para ColorVoz 360 PRO. El color es azul, código hexadecimal dos cuatro cinco seis A seis.",
            self.voice_gender_combo.currentText(), voice_id, self.voice_rate_slider.value(),
        )
        if not ok:
            QMessageBox.warning(self, "Voz", message)

    def show_floating(self):
        if not self.settings.get("floating_enabled", True) and hasattr(self, "floating_enabled_check") and not self.floating_enabled_check.isChecked():
            self.floating_enabled_check.setChecked(True)
        self.floating.set_color(self.last_color["nombre"], self.last_color["hex"], f"Origen: {self.last_source}")
        self.floating.show_at_side()

    def toggle_floating(self):
        if self.floating.isVisible():
            self.floating.hide()
        else:
            self.show_floating()

    def show_main_window(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def closeEvent(self, event):
        self.stop_camera()
        self.voice.stop()
        if self.hotkey_listener:
            try:
                self.hotkey_listener.stop()
            except Exception:
                pass
        self.floating.close()
        event.accept()
