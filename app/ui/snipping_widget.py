from io import BytesIO

from PIL import Image
from PyQt5.QtCore import QBuffer, QIODevice, QPoint, QRect, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QApplication, QWidget


class SnippingWidget(QWidget):
    """
    Полноэкранная форма выделения области экрана:
    поддерживает мультимониторность, DPI-масштабирование и отмену по Esc/ПКМ.
    """

    on_snippet_completed = pyqtSignal(object, QRect)  # (PIL.Image, global QRect)
    on_cancelled = pyqtSignal()

    MIN_SELECTION_SIZE = 8

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setCursor(Qt.CrossCursor)

        self.begin = QPoint()
        self.end = QPoint()
        self.is_drawing = False

        screens = QApplication.screens()
        self.virtual_rect = QRect()
        for scr in screens:
            self.virtual_rect = self.virtual_rect.united(scr.geometry())

        primary = QApplication.primaryScreen()
        self.original_screenshot = primary.grabWindow(
            0,
            self.virtual_rect.x(),
            self.virtual_rect.y(),
            self.virtual_rect.width(),
            self.virtual_rect.height(),
        )
        self.setGeometry(self.virtual_rect)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.original_screenshot)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 120))

        if self.is_drawing:
            rect = QRect(self.begin, self.end).normalized()
            if rect.width() > 0 and rect.height() > 0:
                dpr = self.original_screenshot.devicePixelRatio()
                src_rect = QRect(
                    int(rect.x() * dpr),
                    int(rect.y() * dpr),
                    int(rect.width() * dpr),
                    int(rect.height() * dpr),
                )
                painter.drawPixmap(rect, self.original_screenshot, src_rect)
                painter.setPen(QPen(QColor("#3b82f6"), 2))
                painter.drawRect(rect)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
            self.on_cancelled.emit()
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.close()
            self.on_cancelled.emit()
            return
        if event.button() == Qt.LeftButton:
            self.begin = event.pos()
            self.end = self.begin
            self.is_drawing = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_drawing:
            self.end = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_drawing:
            self.is_drawing = False
            local_rect = QRect(self.begin, self.end).normalized()
            if (
                local_rect.width() < self.MIN_SELECTION_SIZE
                or local_rect.height() < self.MIN_SELECTION_SIZE
            ):
                self.close()
                self.on_cancelled.emit()
                return

            dpr = self.original_screenshot.devicePixelRatio()
            crop_rect = QRect(
                int(local_rect.x() * dpr),
                int(local_rect.y() * dpr),
                int(local_rect.width() * dpr),
                int(local_rect.height() * dpr),
            )
            cropped_pixmap: QPixmap = self.original_screenshot.copy(crop_rect)
            pil_image = self._pixmap_to_pil(cropped_pixmap)

            global_rect = QRect(
                local_rect.x() + self.virtual_rect.x(),
                local_rect.y() + self.virtual_rect.y(),
                local_rect.width(),
                local_rect.height(),
            )
            self.close()
            self.on_snippet_completed.emit(pil_image, global_rect)

    @staticmethod
    def _pixmap_to_pil(pixmap: QPixmap) -> Image.Image:
        qbuf = QBuffer()
        qbuf.open(QIODevice.WriteOnly)
        pixmap.save(qbuf, "PNG")
        return Image.open(BytesIO(bytes(qbuf.data()))).convert("RGB")
