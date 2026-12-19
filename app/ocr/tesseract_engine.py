import os
import time
from dataclasses import dataclass

import pytesseract
from pytesseract import Output
from PIL import Image

from app.constants import AUTO_LANG_NAME, LANGUAGES, OCR_ENGINE_LABEL, TESSERACT_CMD
from app.ocr.preprocess import preprocess_image


@dataclass
class OCRResult:
    text: str
    engine_name: str
    elapsed_ms: float
    confidence: float = 0.0
    word_count: int = 0


class TesseractOCREngine:
    """Модуль распознавания текста на базе нейросетевого LSTM-движка Tesseract 5 (--oem 1)."""

    name = OCR_ENGINE_LABEL

    def __init__(
        self,
        use_preprocess: bool = True,
        upscale: bool = True,
        contrast: float = 1.25,
        auto_invert: bool = True,
    ):
        self.use_preprocess = use_preprocess
        self.upscale = upscale
        self.contrast = contrast
        self.auto_invert = auto_invert
        if os.path.exists(TESSERACT_CMD):
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    @staticmethod
    def _resolve_lang(source_lang: str) -> str:
        if source_lang == AUTO_LANG_NAME:
            return "eng+rus"
        spec = LANGUAGES.get(source_lang)
        return spec.tesseract_code if spec else "eng+rus"

    def _run_tesseract(self, proc_img: Image.Image, lang_code: str) -> tuple[str, float, int]:
        config = r"--oem 1 --psm 6"
        data = pytesseract.image_to_data(
            proc_img,
            lang=lang_code,
            config=config,
            output_type=Output.DICT,
        )
        confidences = []
        for conf_raw, txt in zip(data.get("conf", []), data.get("text", [])):
            if not (txt or "").strip():
                continue
            try:
                c_val = float(conf_raw)
                if c_val >= 0:
                    confidences.append(c_val / 100.0)
            except (ValueError, TypeError):
                pass

        text = pytesseract.image_to_string(proc_img, lang=lang_code, config=config).strip()
        avg_conf = (sum(confidences) / len(confidences)) if confidences else 0.0
        return text, avg_conf, len(confidences)

    def recognize(self, image: Image.Image, source_lang: str) -> OCRResult:
        t0 = time.perf_counter()
        if self.use_preprocess:
            proc_img = preprocess_image(
                image,
                upscale=self.upscale,
                contrast=self.contrast,
                auto_invert=self.auto_invert,
            )
        else:
            proc_img = image.convert("RGB")

        lang_code = self._resolve_lang(source_lang)
        try:
            text, avg_conf, word_cnt = self._run_tesseract(proc_img, lang_code)
            if not text and lang_code != "eng":
                text, avg_conf, word_cnt = self._run_tesseract(proc_img, "eng")
        except Exception as exc:
            raise RuntimeError(f"Ошибка распознавания Tesseract 5 (LSTM): {exc}") from exc

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return OCRResult(
            text=text,
            engine_name=self.name,
            elapsed_ms=elapsed_ms,
            confidence=avg_conf,
            word_count=word_cnt,
        )
