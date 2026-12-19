import os
from typing import Any, Dict, Optional

from PIL import Image
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from app.constants import SOURCE_LANGUAGE_NAMES, TARGET_LANGUAGE_NAMES
from app.database import DatabaseManager
from app.models import User
from app.pipeline import PipelineOutput, TranslationWorker


class FileTranslateDialog(QDialog):
    """
    Распознавание и перевод изображений из файлов (PNG/JPG/BMP/WEBP)
    с сохранением результата в базу данных и текстовый файл.
    """

    translation_saved_signal = pyqtSignal()

    def __init__(
        self,
        db: DatabaseManager,
        user: User,
        config: Dict[str, Any],
        default_src: str,
        default_tgt: str,
        parent=None,
    ):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.config = config
        self.selected_path: str = ""
        self.loaded_image: Optional[Image.Image] = None
        self.worker: Optional[TranslationWorker] = None

        self.setWindowTitle("Перевод изображения с диска")
        self.resize(760, 560)
        self._init_ui(default_src, default_tgt)

    def _init_ui(self, default_src: str, default_tgt: str) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # Выбор файла и языков
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.open_btn = QPushButton("Выбрать изображение...")
        self.open_btn.setObjectName("PrimaryButton")
        self.open_btn.setCursor(Qt.PointingHandCursor)
        self.open_btn.clicked.connect(self._choose_file)
        top_row.addWidget(self.open_btn)

        self.src_combo = QComboBox()
        self.src_combo.addItems(SOURCE_LANGUAGE_NAMES)
        if default_src in SOURCE_LANGUAGE_NAMES:
            self.src_combo.setCurrentText(default_src)
        top_row.addWidget(self.src_combo)

        top_row.addWidget(QLabel("→"))

        self.tgt_combo = QComboBox()
        self.tgt_combo.addItems(TARGET_LANGUAGE_NAMES)
        if default_tgt in TARGET_LANGUAGE_NAMES:
            self.tgt_combo.setCurrentText(default_tgt)
        top_row.addWidget(self.tgt_combo)

        self.run_btn = QPushButton("Распознать и перевести")
        self.run_btn.setObjectName("SuccessButton")
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.setEnabled(False)
        self.run_btn.clicked.connect(self._start_translation)
        top_row.addWidget(self.run_btn)

        root.addLayout(top_row)

        self.path_label = QLabel("Файл не выбран")
        self.path_label.setObjectName("MutedLabel")
        root.addWidget(self.path_label)

        # Превью изображения + результаты OCR и перевода
        body_row = QHBoxLayout()
        body_row.setSpacing(12)

        preview_frame = QFrame()
        preview_frame.setObjectName("CardPanel")
        p_layout = QVBoxLayout(preview_frame)
        p_layout.setContentsMargins(10, 10, 10, 10)
        p_title = QLabel("Предпросмотр изображения")
        p_title.setObjectName("SectionTitle")
        p_layout.addWidget(p_title)

        self.preview_label = QLabel("Выберите PNG/JPG/BMP файл")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(300, 300)
        self.preview_label.setObjectName("MutedLabel")
        p_layout.addWidget(self.preview_label, 1)
        body_row.addWidget(preview_frame, 1)

        text_col = QVBoxLayout()
        text_col.setSpacing(8)

        text_col.addWidget(QLabel("Распознанный текст (OCR):"))
        self.orig_edit = QTextEdit()
        self.orig_edit.setReadOnly(True)
        self.orig_edit.setPlaceholderText("Здесь появится распознанный текст...")
        text_col.addWidget(self.orig_edit, 1)

        text_col.addWidget(QLabel("Результат перевода:"))
        self.trans_edit = QTextEdit()
        self.trans_edit.setPlaceholderText("Здесь появится перевод...")
        text_col.addWidget(self.trans_edit, 1)

        body_row.addLayout(text_col, 1)
        root.addLayout(body_row, 1)

        # Нижняя панель статуса и действий
        bottom_row = QHBoxLayout()
        self.status_label = QLabel("Готово к работе")
        self.status_label.setObjectName("MutedLabel")
        bottom_row.addWidget(self.status_label, 1)

        self.save_txt_btn = QPushButton("Сохранить в .txt")
        self.save_txt_btn.setEnabled(False)
        self.save_txt_btn.clicked.connect(self._save_to_txt)
        bottom_row.addWidget(self.save_txt_btn)

        self.copy_btn = QPushButton("Копировать перевод")
        self.copy_btn.setEnabled(False)
        self.copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.trans_edit.toPlainText()))
        bottom_row.addWidget(self.copy_btn)

        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        bottom_row.addWidget(close_btn)

        root.addLayout(bottom_row)

    def _choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл изображения",
            "",
            "Изображения (*.png *.jpg *.jpeg *.bmp *.webp);;Все файлы (*.*)",
        )
        if not path:
            return
        try:
            img = Image.open(path).convert("RGB")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка чтения файла", f"Не удалось открыть изображение:\n{exc}")
            return

        self.selected_path = path
        self.loaded_image = img
        self.path_label.setText(f"{path} ({img.width}×{img.height} px)")

        pixmap = QPixmap(path)
        scaled = pixmap.scaled(320, 340, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview_label.setPixmap(scaled)
        self.run_btn.setEnabled(True)
        self.status_label.setText("Изображение загружено. Нажмите «Распознать и перевести».")

    def _start_translation(self) -> None:
        if self.loaded_image is None:
            return
        self.run_btn.setEnabled(False)
        self.orig_edit.clear()
        self.trans_edit.clear()
        self.status_label.setText("Выполняется распознавание и перевод...")

        src_lang = self.src_combo.currentText()
        tgt_lang = self.tgt_combo.currentText()
        terms = self.db.get_glossary_terms(source_lang=src_lang, target_lang=tgt_lang)

        self.worker = TranslationWorker(
            image=self.loaded_image,
            source_lang=src_lang,
            target_lang=tgt_lang,
            config=self.config,
            glossary_terms=terms,
            source_type="file",
        )
        self.worker.status_signal.connect(self.status_label.setText)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.error_signal.connect(self._on_error)
        self.worker.start()

    def _on_finished(self, out: PipelineOutput) -> None:
        self.run_btn.setEnabled(True)
        self.orig_edit.setPlainText(out.original_text)
        self.trans_edit.setPlainText(out.translated_text)
        self.save_txt_btn.setEnabled(bool(out.translated_text))
        self.copy_btn.setEnabled(bool(out.translated_text))

        conf_pct = int(out.ocr_confidence * 100)
        extra = f" | Глоссарий: {len(out.applied_terms)}" if out.applied_terms else ""
        self.status_label.setText(
            f"OCR: {int(out.ocr_time_ms)} мс ({conf_pct}%) • Перевод: {int(out.translate_time_ms)} мс{extra}"
        )

        if out.original_text:
            self.db.add_translation(
                user_id=self.user.id,
                src=out.source_lang,
                tgt=out.target_lang,
                orig=out.original_text,
                trans=out.translated_text,
                ocr_engine=out.ocr_engine,
                translator_engine=out.translator_engine,
                ocr_time_ms=out.ocr_time_ms,
                translate_time_ms=out.translate_time_ms,
                ocr_confidence=out.ocr_confidence,
                source_type="file",
            )
            self.db.log_action(
                self.user.id,
                self.user.username,
                "FILE_TRANSLATE",
                f"Переведён файл '{os.path.basename(self.selected_path)}'",
            )
            self.translation_saved_signal.emit()

    def _on_error(self, message: str) -> None:
        self.run_btn.setEnabled(True)
        self.status_label.setText("Ошибка обработки")
        QMessageBox.critical(self, "Ошибка перевода", message)

    def _save_to_txt(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить результат перевода",
            "translation_result.txt",
            "Текстовый файл (*.txt)",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write("=== ИСХОДНЫЙ ТЕКСТ (OCR) ===\n")
            f.write(self.orig_edit.toPlainText() + "\n\n")
            f.write("=== ПЕРЕВОД ===\n")
            f.write(self.trans_edit.toPlainText() + "\n")
        QMessageBox.information(self, "Сохранение", f"Результат сохранён в файл:\n{path}")
