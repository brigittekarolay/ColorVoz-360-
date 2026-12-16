"""ColorVoz 360 PRO — asistente de accesibilidad cromática para Windows."""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox

from interfaz.ventana_principal import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("ColorVoz 360 PRO")
    app.setOrganizationName("ColorVoz")
    app.setFont(QFont("Segoe UI Variable", 10))
    try:
        window = MainWindow()
        window.show()
        return app.exec()
    except Exception as exc:  # deja un registro útil si falla el arranque
        log_path = Path(__file__).resolve().parent / "error_inicio.log"
        log_path.write_text(traceback.format_exc(), encoding="utf-8")
        QMessageBox.critical(
            None,
            "No se pudo iniciar ColorVoz 360 PRO",
            f"{exc}\n\nSe guardó el detalle en:\n{log_path}",
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
