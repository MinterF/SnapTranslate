from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from app.config import ConfigManager
from app.constants import OCR_ENGINE_LABEL, TRANSLATOR_BACKEND_LABEL


class SettingsDialog(QDialog):
    """Настройки горячих клавиш, предобработки OCR и отображения."""

    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("Настройки приложения")
        self.setMinimumWidth(470)
        self._init_ui()
        self._load_values()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        # Группа 1: Горячие клавиши
        hk_group = QGroupBox("Горячие клавиши")
        hk_form = QFormLayout(hk_group)
        hk_form.setSpacing(10)

        self.capture_input = QKeySequenceEdit()
        hk_form.addRow(QLabel("Выделение области экрана:"), self.capture_input)

        self.close_input = QKeySequenceEdit()
        hk_form.addRow(QLabel("Закрытие оверлея:"), self.close_input)
        root.addWidget(hk_group)

        # Группа 2: Распознавание (Tesseract 5 LSTM) и перевод (Google NMT)
        ocr_group = QGroupBox(f"Алгоритмы: {OCR_ENGINE_LABEL} + {TRANSLATOR_BACKEND_LABEL}")
        ocr_form = QFormLayout(ocr_group)
        ocr_form.setSpacing(10)

        self.preprocess_check = QCheckBox("Включить предобработку изображений перед OCR")
        ocr_form.addRow(self.preprocess_check)

        self.upscale_check = QCheckBox("Увеличивать мелкие фрагменты экрана (LANCZOS x2)")
        ocr_form.addRow(self.upscale_check)

        self.invert_check = QCheckBox("Автоинверсия тёмного фона (для тёмных интерфейсов)")
        ocr_form.addRow(self.invert_check)

        self.contrast_spin = QDoubleSpinBox()
        self.contrast_spin.setRange(0.8, 2.2)
        self.contrast_spin.setSingleStep(0.05)
        ocr_form.addRow(QLabel("Коэффициент контраста:"), self.contrast_spin)

        self.glossary_check = QCheckBox("Применять терминологический глоссарий при переводе")
        ocr_form.addRow(self.glossary_check)

        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(3, 30)
        self.timeout_spin.setSuffix(" сек")
        ocr_form.addRow(QLabel("Таймаут сетевого запроса:"), self.timeout_spin)
        root.addWidget(ocr_group)

        # Группа 3: Интерфейс
        ui_group = QGroupBox("Интерфейс и оверлей")
        ui_form = QFormLayout(ui_group)
        ui_form.setSpacing(10)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Тёмная тема", "dark")
        self.theme_combo.addItem("Светлая тема", "light")
        ui_form.addRow(QLabel("Цветовая схема:"), self.theme_combo)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(10, 26)
        self.font_size_spin.setSuffix(" px")
        ui_form.addRow(QLabel("Размер шрифта оверлея:"), self.font_size_spin)
        root.addWidget(ui_group)

        # Кнопки
        btn_row = QHBoxLayout()
        reset_btn = QPushButton("Сбросить по умолчанию")
        reset_btn.clicked.connect(self._reset_defaults)
        btn_row.addWidget(reset_btn)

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

    def _load_values(self) -> None:
        cfg = self.config_manager.data
        self.capture_input.setKeySequence(QKeySequence(cfg.get("capture_hotkey", "f1")))
        self.close_input.setKeySequence(QKeySequence(cfg.get("close_hotkey", "esc")))
        self.preprocess_check.setChecked(bool(cfg.get("ocr_preprocess", True)))
        self.upscale_check.setChecked(bool(cfg.get("ocr_upscale", True)))
        self.invert_check.setChecked(bool(cfg.get("ocr_auto_invert", True)))
        self.contrast_spin.setValue(float(cfg.get("ocr_contrast", 1.25)))
        self.glossary_check.setChecked(bool(cfg.get("apply_glossary", True)))
        self.timeout_spin.setValue(int(cfg.get("request_timeout", 8)))

        t_idx = self.theme_combo.findData(cfg.get("theme", "dark"))
        if t_idx >= 0:
            self.theme_combo.setCurrentIndex(t_idx)
        self.font_size_spin.setValue(int(cfg.get("overlay_font_size", 14)))

    def _reset_defaults(self) -> None:
        answer = QMessageBox.question(
            self,
            "Сброс настроек",
            "Восстановить значения всех параметров по умолчанию?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.config_manager.reset_defaults()
            self._load_values()

    def _save(self) -> None:
        capture_key = self.capture_input.keySequence().toString().lower().replace("meta", "windows").strip()
        close_key = self.close_input.keySequence().toString().lower().replace("meta", "windows").strip()

        cfg = self.config_manager.data
        if capture_key:
            cfg["capture_hotkey"] = capture_key
        if close_key:
            cfg["close_hotkey"] = close_key
        cfg["ocr_preprocess"] = self.preprocess_check.isChecked()
        cfg["ocr_upscale"] = self.upscale_check.isChecked()
        cfg["ocr_auto_invert"] = self.invert_check.isChecked()
        cfg["ocr_contrast"] = round(self.contrast_spin.value(), 2)
        cfg["apply_glossary"] = self.glossary_check.isChecked()
        cfg["request_timeout"] = self.timeout_spin.value()
        cfg["theme"] = self.theme_combo.currentData()
        cfg["overlay_font_size"] = self.font_size_spin.value()

        self.config_manager.save()
        self.accept()
