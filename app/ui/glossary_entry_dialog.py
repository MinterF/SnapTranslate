from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from app.constants import TARGET_LANGUAGE_NAMES
from app.models import GlossaryTerm


class GlossaryEntryDialog(QDialog):
    """Диалог добавления и редактирования записи терминологического глоссария."""

    def __init__(self, term: Optional[GlossaryTerm] = None, parent=None):
        super().__init__(parent)
        self.term = term
        self.setWindowTitle("Редактирование термина" if term else "Добавление термина в глоссарий")
        self.setFixedWidth(450)
        self._init_ui()
        if term:
            self._populate(term)

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.src_term_input = QLineEdit()
        self.src_term_input.setPlaceholderText("Например: neural network")
        form.addRow(QLabel("Исходный термин*:"), self.src_term_input)

        self.tgt_term_input = QLineEdit()
        self.tgt_term_input.setPlaceholderText("Например: нейронная сеть")
        form.addRow(QLabel("Утверждённый перевод*:"), self.tgt_term_input)

        self.src_lang_combo = QComboBox()
        self.src_lang_combo.addItems(TARGET_LANGUAGE_NAMES)
        self.src_lang_combo.setCurrentText("Английский")
        form.addRow(QLabel("Исходный язык:"), self.src_lang_combo)

        self.tgt_lang_combo = QComboBox()
        self.tgt_lang_combo.addItems(TARGET_LANGUAGE_NAMES)
        self.tgt_lang_combo.setCurrentText("Русский")
        form.addRow(QLabel("Целевой язык:"), self.tgt_lang_combo)

        self.category_input = QLineEdit()
        self.category_input.setPlaceholderText("ИИ и ML, Интерфейс, Право, Медицина...")
        self.category_input.setText("Общее")
        form.addRow(QLabel("Категория:"), self.category_input)

        self.comment_input = QTextEdit()
        self.comment_input.setFixedHeight(75)
        self.comment_input.setPlaceholderText("Пояснение к применению термина (необязательно)")
        form.addRow(QLabel("Комментарий:"), self.comment_input)

        root.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("Сохранить термин")
        save_btn.setObjectName("PrimaryButton")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.clicked.connect(self._validate_and_accept)
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)

    def _populate(self, term: GlossaryTerm) -> None:
        self.src_term_input.setText(term.source_term)
        self.tgt_term_input.setText(term.target_term)
        if term.source_lang in TARGET_LANGUAGE_NAMES:
            self.src_lang_combo.setCurrentText(term.source_lang)
        if term.target_lang in TARGET_LANGUAGE_NAMES:
            self.tgt_lang_combo.setCurrentText(term.target_lang)
        self.category_input.setText(term.category)
        self.comment_input.setPlainText(term.comment)

    def _validate_and_accept(self) -> None:
        if not self.src_term_input.text().strip():
            QMessageBox.warning(self, "Проверка данных", "Укажите исходный термин.")
            return
        if not self.tgt_term_input.text().strip():
            QMessageBox.warning(self, "Проверка данных", "Укажите перевод термина.")
            return
        if self.src_lang_combo.currentText() == self.tgt_lang_combo.currentText():
            QMessageBox.warning(self, "Проверка данных", "Исходный и целевой языки должны отличаться.")
            return
        self.accept()

    def get_values(self) -> dict:
        return {
            "source_term": self.src_term_input.text().strip(),
            "target_term": self.tgt_term_input.text().strip(),
            "source_lang": self.src_lang_combo.currentText(),
            "target_lang": self.tgt_lang_combo.currentText(),
            "category": self.category_input.text().strip() or "Общее",
            "comment": self.comment_input.toPlainText().strip(),
        }
