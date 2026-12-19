from typing import Optional

import keyboard
from PIL import Image
from PyQt5.QtCore import QPoint, QRect, Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizeGrip,
    QVBoxLayout,
    QWidget,
)


class OverlayWidget(QFrame):
    """Плавающая форма вывода результата экранного перевода поверх выделенной области."""

    close_signal = pyqtSignal()
    favorite_toggled_signal = pyqtSignal(int)

    TITLE_HEIGHT = 30
    MIN_WIDTH = 280
    MIN_HEIGHT = 96

    def __init__(
        self,
        rect: QRect,
        text: str = "Распознавание и перевод...",
        close_hotkey: str = "esc",
        font_size: int = 14,
        source_image: Optional[Image.Image] = None,
    ):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setObjectName("OverlayWidget")
        self.setStyleSheet("#OverlayWidget { background-color: transparent; }")

        self._record_id: int = 0
        self._is_favorite: bool = False
        self._source_image = source_image
        self._font_size = max(10, min(28, int(font_size)))

        width = max(rect.width(), self.MIN_WIDTH)
        height = max(rect.height() + self.TITLE_HEIGHT, self.MIN_HEIGHT)
        self.setGeometry(QRect(rect.x(), max(0, rect.y() - self.TITLE_HEIGHT), width, height))
        self.setMinimumSize(self.MIN_WIDTH, self.MIN_HEIGHT)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Заголовочная панель оверлея
        self.title_bar = QFrame()
        self.title_bar.setFixedHeight(self.TITLE_HEIGHT)
        self.title_bar.setStyleSheet(
            "background-color: rgba(22, 23, 26, 235);"
            "border-top-left-radius: 8px;"
            "border-top-right-radius: 8px;"
            "border-bottom: 1px solid rgba(255, 255, 255, 22);"
        )
        title_layout = QHBoxLayout(self.title_bar)
        title_layout.setContentsMargins(10, 0, 6, 0)
        title_layout.setSpacing(5)

        self.meta_label = QLabel("Обработка...")
        self.meta_label.setStyleSheet(
            "color: #a3aab5; font-size: 11px; border: none; background: transparent;"
        )
        title_layout.addWidget(self.meta_label, 1)

        btn_style = (
            "QPushButton { background: rgba(255,255,255,18); color: #e8eaed; border: none;"
            "border-radius: 4px; padding: 2px 7px; font-size: 11px; }"
            "QPushButton:hover { background: rgba(15,118,110,230); color: #ffffff; }"
        )

        self.fav_btn = QPushButton("☆")
        self.fav_btn.setToolTip("Добавить в избранное")
        self.fav_btn.setCursor(Qt.PointingHandCursor)
        self.fav_btn.setStyleSheet(btn_style)
        self.fav_btn.setEnabled(False)
        self.fav_btn.clicked.connect(self._toggle_fav)
        title_layout.addWidget(self.fav_btn)

        if self._source_image is not None:
            self.save_img_btn = QPushButton("PNG")
            self.save_img_btn.setToolTip("Сохранить фрагмент экрана на диск")
            self.save_img_btn.setCursor(Qt.PointingHandCursor)
            self.save_img_btn.setStyleSheet(btn_style)
            self.save_img_btn.clicked.connect(self._save_image)
            title_layout.addWidget(self.save_img_btn)

        self.copy_btn = QPushButton("Копировать")
        self.copy_btn.setCursor(Qt.PointingHandCursor)
        self.copy_btn.setStyleSheet(btn_style)
        self.copy_btn.clicked.connect(self._copy_text)
        title_layout.addWidget(self.copy_btn)

        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(22, 22)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setStyleSheet(
            "QPushButton { background: transparent; color: #94a3b8; border: none; font-size: 12px; }"
            "QPushButton:hover { color: #ffffff; background: rgba(239,68,68,190); border-radius: 4px; }"
        )
        self.close_btn.clicked.connect(self.close)
        title_layout.addWidget(self.close_btn)

        layout.addWidget(self.title_bar)

        # Тело с прокручиваемым текстом
        self.body_frame = QFrame()
        self.body_frame.setStyleSheet(
            "background-color: rgba(22, 23, 26, 240);"
            "border-bottom-left-radius: 8px;"
            "border-bottom-right-radius: 8px;"
        )
        body_layout = QVBoxLayout(self.body_frame)
        body_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent;")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(12, 10, 14, 14)

        self.label = QLabel(text)
        self.label.setStyleSheet(
            f"color: #f8fafc; font-size: {self._font_size}px; font-weight: 500;"
            "background: transparent; border: none;"
        )
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.label.setCursor(Qt.IBeamCursor)
        content_layout.addWidget(self.label)
        content_layout.addStretch()

        self.scroll.setWidget(content_widget)
        body_layout.addWidget(self.scroll)
        layout.addWidget(self.body_frame)

        self.size_grip = QSizeGrip(self)
        self.size_grip.setStyleSheet("background-color: transparent;")
        self.size_grip.resize(18, 18)

        self.close_signal.connect(self.close)
        self.hotkey_hook = None
        if close_hotkey:
            try:
                self.hotkey_hook = keyboard.add_hotkey(close_hotkey, lambda: self.close_signal.emit())
            except Exception:
                self.hotkey_hook = None

        self._moving = False
        self._drag_start_pos = QPoint()

    def set_result(self, translated_text: str, meta_text: str = "", record_id: int = 0) -> None:
        self.label.setText(translated_text)
        self.meta_label.setText(meta_text.strip() or "Перевод")
        if record_id > 0:
            self._record_id = record_id
            self.fav_btn.setEnabled(True)

    def set_error(self, error_text: str) -> None:
        self.meta_label.setText("Ошибка")
        self.label.setStyleSheet(
            "color: #fca5a5; font-size: 13px; font-weight: 500; background: transparent; border: none;"
        )
        self.label.setText(error_text)

    def _toggle_fav(self) -> None:
        if self._record_id <= 0:
            return
        self._is_favorite = not self._is_favorite
        self.fav_btn.setText("★" if self._is_favorite else "☆")
        self.favorite_toggled_signal.emit(self._record_id)

    def _save_image(self) -> None:
        if self._source_image is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить выделенный фрагмент",
            "screenshot.png",
            "PNG изображение (*.png);;JPEG изображение (*.jpg)",
        )
        if path:
            self._source_image.save(path)

    def _copy_text(self) -> None:
        QApplication.clipboard().setText(self.label.text())
        self.copy_btn.setText("Скопировано ✓")
        QTimer.singleShot(1400, lambda: self.copy_btn.setText("Копировать"))

    def resizeEvent(self, event):
        self.size_grip.move(self.width() - 18, self.height() - 18)
        super().resizeEvent(event)

    def closeEvent(self, event):
        if self.hotkey_hook is not None:
            try:
                keyboard.remove_hotkey(self.hotkey_hook)
            except Exception:
                pass
            self.hotkey_hook = None
        super().closeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.title_bar.geometry().contains(event.pos()):
            self._moving = True
            self._drag_start_pos = event.globalPos() - self.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._moving:
            self.move(event.globalPos() - self._drag_start_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._moving:
            self._moving = False
        super().mouseReleaseEvent(event)
