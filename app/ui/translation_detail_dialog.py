from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from app.database import DatabaseManager
from app.models import TranslationRecord, User


class TranslationDetailDialog(QDialog):
    """
    Просмотр и редактирование записи истории переводов: текст перевода,
    заметка, отметки «Избранное» и «Проверено лингвистом».
    """

    def __init__(self, db: DatabaseManager, record: TranslationRecord, user: User, parent=None):
        super().__init__(parent)
        self.db = db
        self.record = record
        self.user = user
        self.deleted = False

        self.setWindowTitle(f"Запись перевода #{record.id}")
        self.resize(560, 480)
        self._init_ui()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        src_type_txt = "Захват экрана" if self.record.source_type == "screen" else "Файл изображения"
        conf_pct = int(self.record.ocr_confidence * 100)
        meta = QLabel(
            f"Дата: {self.record.created_at}  •  Направление: {self.record.source_lang} → {self.record.target_lang}\n"
            f"Источник: {src_type_txt}  •  OCR: {self.record.ocr_engine} ({int(self.record.ocr_time_ms)} мс, {conf_pct}%)  •  "
            f"Перевод: {int(self.record.translate_time_ms)} мс"
        )
        meta.setObjectName("MutedLabel")
        meta.setWordWrap(True)
        root.addWidget(meta)

        root.addWidget(QLabel("Исходный распознанный текст (OCR):"))
        self.orig_edit = QTextEdit()
        self.orig_edit.setReadOnly(True)
        self.orig_edit.setPlainText(self.record.original_text)
        self.orig_edit.setMaximumHeight(120)
        root.addWidget(self.orig_edit)

        root.addWidget(QLabel("Перевод (можно скорректировать):"))
        self.trans_edit = QTextEdit()
        self.trans_edit.setPlainText(self.record.translated_text)
        root.addWidget(self.trans_edit, 1)

        root.addWidget(QLabel("Примечание:"))
        self.notes_input = QLineEdit(self.record.notes)
        self.notes_input.setPlaceholderText("Комментарий или контекст использования...")
        root.addWidget(self.notes_input)

        flags_row = QHBoxLayout()
        self.fav_check = QCheckBox("В избранном (★)")
        self.fav_check.setChecked(self.record.is_favorite)
        flags_row.addWidget(self.fav_check)

        self.verified_check = QCheckBox("Проверено лингвистом (✓)")
        self.verified_check.setChecked(self.record.is_verified)
        self.verified_check.setEnabled(self.user.can_edit_glossary)
        flags_row.addWidget(self.verified_check)
        flags_row.addStretch()
        root.addLayout(flags_row)

        btn_row = QHBoxLayout()
        del_btn = QPushButton("Удалить запись")
        del_btn.setObjectName("DangerButton")
        del_btn.clicked.connect(self._delete)
        btn_row.addWidget(del_btn)

        copy_btn = QPushButton("Копировать перевод")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.trans_edit.toPlainText()))
        btn_row.addWidget(copy_btn)

        btn_row.addStretch()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("Сохранить")
        save_btn.setObjectName("PrimaryButton")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)

    def _save(self) -> None:
        trans = self.trans_edit.toPlainText().strip()
        if not trans:
            QMessageBox.warning(self, "Проверка", "Текст перевода не может быть пустым.")
            return
        self.db.update_translation(
            record_id=self.record.id,
            translated_text=trans,
            is_favorite=self.fav_check.isChecked(),
            is_verified=self.verified_check.isChecked(),
            notes=self.notes_input.text(),
            actor=self.user,
        )
        self.accept()

    def _delete(self) -> None:
        ans = QMessageBox.question(
            self,
            "Удаление записи",
            f"Удалить запись #{self.record.id} из истории переводов?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            self.db.delete_translation(self.record.id, self.user)
            self.deleted = True
            self.accept()
