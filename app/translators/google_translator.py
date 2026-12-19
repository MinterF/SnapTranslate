import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass

from app.constants import AUTO_LANG_NAME, LANGUAGES, TRANSLATOR_BACKEND_LABEL


@dataclass
class TranslationResult:
    translated_text: str
    engine_name: str
    elapsed_ms: float
    detected_source_lang: str = ""


class GoogleCloudTranslator:
    """Нейросетевой облачный переводчик (Google NMT API с резервом deep-translator)."""

    name = TRANSLATOR_BACKEND_LABEL

    def __init__(self, timeout: int = 8):
        self.timeout = max(3, int(timeout))

    @staticmethod
    def _resolve_codes(source_lang: str, target_lang: str) -> tuple[str, str]:
        if source_lang == AUTO_LANG_NAME:
            src_code = "auto"
        else:
            src_code = LANGUAGES.get(source_lang, LANGUAGES["Английский"]).iso_code
        tgt_code = LANGUAGES.get(target_lang, LANGUAGES["Русский"]).iso_code
        return src_code, tgt_code

    def translate(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        t0 = time.perf_counter()
        if not text.strip():
            return TranslationResult("", self.name, 0.0)

        src_code, tgt_code = self._resolve_codes(source_lang, target_lang)
        detected = ""

        try:
            url = (
                "https://translate.googleapis.com/translate_a/single"
                f"?client=gtx&sl={src_code}&tl={tgt_code}&dt=t&q={urllib.parse.quote(text)}"
            )
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            if data and isinstance(data, list) and data[0]:
                parts = [item[0] for item in data[0] if item and item[0]]
                translated = "".join(parts).strip()
                if len(data) > 2 and isinstance(data[2], str):
                    detected = data[2]
                if translated:
                    return TranslationResult(
                        translated_text=translated,
                        engine_name=self.name,
                        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                        detected_source_lang=detected,
                    )
        except Exception as primary_exc:
            try:
                from deep_translator import GoogleTranslator as DeepGoogleTranslator

                translated = DeepGoogleTranslator(source=src_code, target=tgt_code).translate(text)
                if translated and translated.strip():
                    return TranslationResult(
                        translated_text=translated.strip(),
                        engine_name=f"{self.name} (fallback)",
                        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                    )
            except Exception as fallback_exc:
                raise RuntimeError(
                    f"Ошибка сетевого перевода Google Translate: {primary_exc}; резервный канал: {fallback_exc}"
                ) from fallback_exc

        return TranslationResult(
            translated_text=text,
            engine_name=self.name,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        )
