import tempfile
import unittest
from pathlib import Path

from funciones.reconocimiento_color import identificar_color, color_hex
from funciones.contraste import evaluar_contraste, mejor_texto
from servicios.historial import HistoryStore
from servicios.configuracion import SettingsStore


class ColorCoreTests(unittest.TestCase):
    def test_rgb_to_hex(self):
        self.assertEqual(color_hex((36, 86, 166)), "#2456A6")

    def test_identify_color_returns_rgb(self):
        result = identificar_color((36, 86, 166))
        self.assertEqual(result["rgb"], (36, 86, 166))
        self.assertEqual(result["hex"], "#2456A6")
        self.assertTrue(result["nombre"])

    def test_white_black_contrast(self):
        result = evaluar_contraste("#FFFFFF", "#000000")
        self.assertGreater(result["ratio"], 20)
        self.assertTrue(result["normal"])

    def test_best_text_color(self):
        text_color, ratio = mejor_texto("#2456A6")
        self.assertIn(text_color, ("#FFFFFF", "#111111"))
        self.assertGreater(ratio, 1)

    def test_history_add_and_favorite(self):
        with tempfile.TemporaryDirectory() as temp:
            store = HistoryStore(Path(temp) / "history.db")
            store.add("Pantalla", "Azul", "#2456A6", (36, 86, 166))
            rows = store.list()
            self.assertEqual(len(rows), 1)
            store.toggle_favorite(rows[0][0])
            self.assertEqual(len(store.list(favorites_only=True)), 1)

    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as temp:
            store = SettingsStore(Path(temp) / "settings.json")
            store.set("theme", "Obsidiana y amatista")
            reopened = SettingsStore(Path(temp) / "settings.json")
            self.assertEqual(reopened.get("theme"), "Obsidiana y amatista")


if __name__ == "__main__":
    unittest.main(verbosity=2)
