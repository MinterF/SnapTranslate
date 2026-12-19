import json
import os
from typing import Any, Dict

from app.constants import CONFIG_PATH

DEFAULT_CONFIG: Dict[str, Any] = {
    "capture_hotkey": "f1",
    "close_hotkey": "esc",
    "ocr_preprocess": True,
    "ocr_upscale": True,
    "ocr_auto_invert": True,
    "ocr_contrast": 1.25,
    "apply_glossary": True,
    "request_timeout": 8,
    "theme": "dark",
    "source_lang": "Автоопределение",
    "target_lang": "Русский",
    "overlay_font_size": 14,
}


class ConfigManager:
    """Менеджер пользовательской конфигурации (config.json)."""

    def __init__(self, path: str = CONFIG_PATH):
        self.path = path
        self.data: Dict[str, Any] = DEFAULT_CONFIG.copy()
        self.load()

    def load(self) -> Dict[str, Any]:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    merged = DEFAULT_CONFIG.copy()
                    for key in DEFAULT_CONFIG:
                        if key in loaded:
                            merged[key] = loaded[key]
                    self.data = merged
            except Exception as exc:
                print(f"[Config] Ошибка чтения конфигурации {self.path}: {exc}")
                self.data = DEFAULT_CONFIG.copy()
        else:
            self.save()
        return self.data

    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=4, ensure_ascii=False)

    def reset_defaults(self) -> None:
        self.data = DEFAULT_CONFIG.copy()
        self.save()

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.data[key] = value
