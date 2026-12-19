import io
import json
import sys
import types
import unittest
from unittest.mock import patch

from app.translators.google_translator import GoogleCloudTranslator


class _FakeHTTPResponse:
    def __init__(self, payload: bytes):
        self._buf = io.BytesIO(payload)

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestGoogleCloudTranslator(unittest.TestCase):
    def test_resolve_codes_auto_and_named_languages(self) -> None:
        self.assertEqual(
            GoogleCloudTranslator._resolve_codes("Автоопределение", "Русский"),
            ("auto", "ru"),
        )
        self.assertEqual(
            GoogleCloudTranslator._resolve_codes("Английский", "Немецкий"),
            ("en", "de"),
        )

    def test_empty_text_skips_network(self) -> None:
        translator = GoogleCloudTranslator(timeout=5)
        with patch("urllib.request.urlopen") as mock_open:
            res = translator.translate("   ", "Английский", "Русский")
        mock_open.assert_not_called()
        self.assertEqual(res.translated_text, "")
        self.assertEqual(res.elapsed_ms, 0.0)

    def test_primary_endpoint_parses_segments_and_detected_lang(self) -> None:
        payload = json.dumps([[["Привет, ", "Hello, "], ["мир!", "world!"]], None, "en"]).encode("utf-8")
        translator = GoogleCloudTranslator(timeout=5)
        with patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(payload)):
            res = translator.translate("Hello, world!", "Автоопределение", "Русский")
        self.assertEqual(res.translated_text, "Привет, мир!")
        self.assertEqual(res.detected_source_lang, "en")
        self.assertNotIn("fallback", res.engine_name)

    def test_falls_back_to_deep_translator_on_primary_failure(self) -> None:
        fake_mod = types.ModuleType("deep_translator")

        class _FakeDeep:
            def __init__(self, source, target):
                self.source = source
                self.target = target

            def translate(self, text):
                return "Резервный перевод"

        fake_mod.GoogleTranslator = _FakeDeep

        translator = GoogleCloudTranslator(timeout=5)
        with patch("urllib.request.urlopen", side_effect=OSError("network down")), patch.dict(
            sys.modules, {"deep_translator": fake_mod}
        ):
            res = translator.translate("Hello", "Английский", "Русский")
        self.assertEqual(res.translated_text, "Резервный перевод")
        self.assertIn("(fallback)", res.engine_name)


if __name__ == "__main__":
    unittest.main()
