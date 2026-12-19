import json
import os
import tempfile
import unittest

from app.config import ConfigManager, DEFAULT_CONFIG


class TestConfigManager(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg_path = os.path.join(self.tmp.name, "config.json")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_creates_default_config_when_missing(self) -> None:
        cfg = ConfigManager(self.cfg_path)
        self.assertTrue(os.path.exists(self.cfg_path))
        self.assertEqual(cfg.data, DEFAULT_CONFIG)

    def test_clamps_numeric_and_invalid_values(self) -> None:
        with open(self.cfg_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "ocr_contrast": 9.9,
                    "request_timeout": 1,
                    "overlay_font_size": 100,
                    "theme": "purple",
                    "ocr_preprocess": "yes",
                    "capture_hotkey": "   ",
                    "unknown_key": 123,
                },
                f,
            )
        cfg = ConfigManager(self.cfg_path)
        self.assertEqual(cfg.get("ocr_contrast"), 2.5)
        self.assertEqual(cfg.get("request_timeout"), 3)
        self.assertEqual(cfg.get("overlay_font_size"), 28)
        self.assertEqual(cfg.get("theme"), "dark")
        self.assertTrue(cfg.get("ocr_preprocess"))
        self.assertEqual(cfg.get("capture_hotkey"), "f1")
        self.assertNotIn("unknown_key", cfg.data)

    def test_corrupted_json_falls_back_to_defaults(self) -> None:
        with open(self.cfg_path, "w", encoding="utf-8") as f:
            f.write("{broken json")
        cfg = ConfigManager(self.cfg_path)
        self.assertEqual(cfg.data, DEFAULT_CONFIG)

    def test_save_and_reset_defaults(self) -> None:
        cfg = ConfigManager(self.cfg_path)
        cfg.set("theme", "light")
        cfg.set("overlay_font_size", 18)
        cfg.save()

        reloaded = ConfigManager(self.cfg_path)
        self.assertEqual(reloaded.get("theme"), "light")
        self.assertEqual(reloaded.get("overlay_font_size"), 18)

        reloaded.reset_defaults()
        self.assertEqual(reloaded.data, DEFAULT_CONFIG)


if __name__ == "__main__":
    unittest.main()
