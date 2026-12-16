"""Preferencias locales de ColorVoz 360 PRO."""
import json
from pathlib import Path

DEFAULTS = {
    "voice_gender": "Automática",
    "voice_id": "",
    "voice_rate": 165,
    "auto_speak": True,
    "speech_detail": "Nombre + HEX",
    "floating_enabled": True,
    "profile": "Sin perfil",
    "theme": "Black Edition",
    "large_text": False,
    "high_contrast": False,
    "accessible_mode": False,
}


class SettingsStore:
    def __init__(self, path=None):
        self.path = Path(path) if path else Path(__file__).resolve().parents[1] / "data" / "preferencias.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.values = DEFAULTS.copy()
        self.load()

    def load(self):
        try:
            if self.path.exists():
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(saved, dict):
                    self.values.update(saved)
        except (OSError, json.JSONDecodeError):
            self.values = DEFAULTS.copy()
        return self.values

    def get(self, key, default=None):
        return self.values.get(key, default)

    def set(self, key, value):
        self.values[key] = value
        self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.values, ensure_ascii=False, indent=2), encoding="utf-8")
