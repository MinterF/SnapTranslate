from dataclasses import dataclass, field
from typing import Any, Dict, List

from PIL import Image
from PyQt5.QtCore import QThread, pyqtSignal

from app.models import GlossaryTerm
from app.ocr.tesseract_engine import TesseractOCREngine
from app.translators.glossary_postproc import apply_glossary_terms
from app.translators.google_translator import GoogleCloudTranslator


@dataclass
class PipelineOutput:
    source_lang: str
    target_lang: str
    original_text: str
    translated_text: str
    ocr_engine: str
    translator_engine: str
    ocr_time_ms: float
    translate_time_ms: float
    ocr_confidence: float = 0.0
    source_type: str = "screen"
    applied_terms: List[str] = field(default_factory=list)


class TranslationWorker(QThread):
    """Асинхронный рабочий поток: OCR (Tesseract 5 LSTM) → NMT (Google Translate) → Глоссарий."""

    status_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(object)  # PipelineOutput
    error_signal = pyqtSignal(str)

    def __init__(
        self,
        image: Image.Image,
        source_lang: str,
        target_lang: str,
        config: Dict[str, Any],
        glossary_terms: List[GlossaryTerm],
        source_type: str = "screen",
    ):
        super().__init__()
        self.image = image
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.config = dict(config)
        self.glossary_terms = list(glossary_terms)
        self.source_type = source_type

    def run(self) -> None:
        try:
            ocr_engine = TesseractOCREngine(
                use_preprocess=bool(self.config.get("ocr_preprocess", True)),
                upscale=bool(self.config.get("ocr_upscale", True)),
                contrast=float(self.config.get("ocr_contrast", 1.25)),
                auto_invert=bool(self.config.get("ocr_auto_invert", True)),
            )
            translator = GoogleCloudTranslator(
                timeout=int(self.config.get("request_timeout", 8)),
            )

            self.status_signal.emit(f"Распознавание текста ({ocr_engine.name})...")
            ocr_res = ocr_engine.recognize(self.image, self.source_lang)

            if not ocr_res.text.strip():
                self.finished_signal.emit(
                    PipelineOutput(
                        source_lang=self.source_lang,
                        target_lang=self.target_lang,
                        original_text="",
                        translated_text="Текст на выделенной области не найден.",
                        ocr_engine=ocr_res.engine_name,
                        translator_engine=translator.name,
                        ocr_time_ms=ocr_res.elapsed_ms,
                        translate_time_ms=0.0,
                        ocr_confidence=ocr_res.confidence,
                        source_type=self.source_type,
                    )
                )
                return

            self.status_signal.emit(f"Перевод ({translator.name})...")
            t_res = translator.translate(ocr_res.text, self.source_lang, self.target_lang)

            final_text = t_res.translated_text
            applied_terms: List[str] = []
            if self.config.get("apply_glossary", True) and self.glossary_terms:
                final_text, applied_terms = apply_glossary_terms(
                    ocr_res.text,
                    final_text,
                    self.glossary_terms,
                )

            self.finished_signal.emit(
                PipelineOutput(
                    source_lang=self.source_lang,
                    target_lang=self.target_lang,
                    original_text=ocr_res.text,
                    translated_text=final_text,
                    ocr_engine=ocr_res.engine_name,
                    translator_engine=t_res.engine_name,
                    ocr_time_ms=ocr_res.elapsed_ms,
                    translate_time_ms=t_res.elapsed_ms,
                    ocr_confidence=ocr_res.confidence,
                    source_type=self.source_type,
                    applied_terms=applied_terms,
                )
            )
        except Exception as exc:
            self.error_signal.emit(str(exc))
