import sys
import sqlite3
import keyboard
import json
import ctypes
import queue
import time
import os
from PIL import Image, ImageGrab
import pytesseract
from deep_translator import GoogleTranslator
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QComboBox, QLabel, QPushButton, 
                             QStackedWidget, QListWidget, QListWidgetItem, QFrame,
                             QLineEdit, QFormLayout, QMessageBox, QKeySequenceEdit, 
                             QScrollArea, QSystemTrayIcon, QMenu, QAction, QStyle, 
                             QDoubleSpinBox, QSizeGrip)
from PyQt5.QtCore import Qt, QRect, QPoint, QTimer, pyqtSignal, QThread
from PyQt5.QtGui import QFont, QPainter, QColor, QPen, QKeySequence

# ==========================================
# Динамический путь к Tesseract OCR
# ==========================================
# Проверяем, запущена ли программа как .exe или как скрипт .py
if getattr(sys, 'frozen', False):
    # Если это скомпилированный .exe, берем папку, где лежит сам .exe
    base_path = os.path.dirname(sys.executable)
else:
    # Если это скрипт, берем папку, где лежит main.py
    base_path = os.path.dirname(os.path.abspath(__file__))

# Программа будет искать Tesseract в папке рядом с собой
tess_path = os.path.join(base_path, 'Tesseract-OCR', 'tesseract.exe')
pytesseract.pytesseract.tesseract_cmd = tess_path

# ==========================================
# Класс: Фоновый поток Live-перевода
# ==========================================
class AutoTranslatorThread(QThread):
    update_signal = pyqtSignal(str)

    def __init__(self, tess_lang, source_code, target_code):
        super().__init__()
        self.tess_lang = tess_lang
        self.source_code = source_code
        self.target_code = target_code
        self.is_running = True
        self.image_queue = queue.Queue()

    def run(self):
        last_text = ""
        while self.is_running:
            try:
                img = self.image_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            try:
                text = pytesseract.image_to_string(img, lang=self.tess_lang).strip()
                clean_text = " ".join(text.split())
                
                if clean_text and len(clean_text) > 1 and clean_text != last_text:
                    print(f"[Auto-OCR] Увидел новый текст: {clean_text}")
                    last_text = clean_text
                    translator = GoogleTranslator(source=self.source_code, target=self.target_code)
                    translated = translator.translate(text)
                    self.update_signal.emit(translated)
            except Exception as e:
                print(f"Ошибка автоперевода: {e}")

    def stop(self):
        self.is_running = False
        self.wait() 


# ==========================================
# Класс: Работа с базой данных (SQLite)
# ==========================================
class DatabaseManager:
    def __init__(self, db_name="history.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_lang TEXT,
                target_lang TEXT,
                original_text TEXT,
                translated_text TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()

    def get_history(self):
        self.cursor.execute("SELECT source_lang, target_lang, original_text, translated_text FROM translations ORDER BY date DESC")
        return self.cursor.fetchall()

    def add_translation(self, src, tgt, orig, trans):
        self.cursor.execute('''
            INSERT INTO translations (source_lang, target_lang, original_text, translated_text)
            VALUES (?, ?, ?, ?)
        ''', (src, tgt, orig, trans))
        self.conn.commit()


# ==========================================
# Глобальные QSS Стили приложения
# ==========================================
STYLESHEET = """
QMainWindow {
    background-color: #2e2e2e;
}
* {
    font-family: "Segoe UI", "Roboto", "Helvetica Neue", Arial, sans-serif;
}
#WhiteContainer {
    background-color: #ffffff;
    border-radius: 25px;
}
QComboBox {
    background-color: #d8d8d8;
    border-radius: 15px;
    padding: 5px 15px;
    font-weight: 500;
    min-width: 100px;
}
QComboBox::drop-down {
    border: 0px;
}
QPushButton {
    background-color: #a4cbf2;
    border-radius: 15px;
    padding: 10px;
    font-weight: 600;
    font-size: 13px;
    color: #222;
}
QPushButton:hover {
    background-color: #8cbbea;
}
QPushButton#SwapButton {
    background-color: transparent;
    font-size: 18px;
    padding: 0px;
}
QPushButton#SwapButton:hover {
    color: #0056b3;
    background-color: transparent;
}
QPushButton#BackButton {
    background-color: #d8d8d8;
    border-radius: 15px;
    padding: 8px 30px;
}
QPushButton#BackButton:hover {
    background-color: #c0c0c0;
}
QListWidget {
    background-color: #d8d8d8;
    border-radius: 15px;
    padding: 10px;
    outline: 0;
    font-size: 13px;
}
QListWidget::item {
    background-color: transparent;
    border-bottom: 1px solid #ffffff;
    padding: 10px;
}
QListWidget::item:selected {
    background-color: #c0c0c0;
    color: black;
    border-radius: 5px;
}
QLabel#HistoryTitle {
    font-size: 15px;
    font-weight: bold;
    color: #333;
}
"""

# ==========================================
# Класс: Главное окно приложения
# ==========================================
class TranslatorApp(QMainWindow):
    show_snipping_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.db = DatabaseManager()
        self.load_config()
        
        self.show_snipping_signal.connect(self.start_snipping)
        self.initUI()
        self.loadHistory()
        self.setup_hotkeys() 

    def load_config(self):
        self.config_file = "config.json"
        self.default_config = {
            "capture_hotkey": "ctrl+shift+e",
            "close_hotkey": "esc",
            "auto_interval": 1.5 
        }
        if os.path.exists(self.config_file):
            with open(self.config_file, "r", encoding="utf-8") as f:
                self.config = json.load(f)
        else:
            self.config = self.default_config.copy()
            self.save_config()

    def save_config(self):
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=4)

    def initUI(self):
        self.setWindowTitle("Экранный Переводчик")
        self.resize(400, 600)
        self.setStyleSheet(STYLESHEET)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Менеджер переключения страниц (Главная / Настройки)
        self.stacked_widget = QStackedWidget()
        
        self.page_main = QWidget()
        self.setup_main_page()
        self.stacked_widget.addWidget(self.page_main)

        self.page_settings = QWidget()
        self.setup_settings_page()
        self.stacked_widget.addWidget(self.page_settings)

        main_layout.addWidget(self.stacked_widget)

        # Настройка системного трея
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.style().standardIcon(QStyle.SP_DesktopIcon))

        tray_menu = QMenu()
        show_action = QAction("Открыть главное меню", self)
        show_action.triggered.connect(self.showNormal)
        quit_action = QAction("Выход", self)
        quit_action.triggered.connect(QApplication.instance().quit)

        tray_menu.addAction(show_action)
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)
        self.tray_icon.show()

    def tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()
            self.activateWindow()

    def closeEvent(self, event):
        # Сворачивание в трей вместо закрытия приложения
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "Экранный Переводчик",
            "Программа работает в фоне. Нажми свои горячие клавиши для перевода!",
            QSystemTrayIcon.Information,
            2000
        )

    def setup_main_page(self):
        layout = QVBoxLayout(self.page_main)
        layout.setContentsMargins(0, 0, 0, 0)

        white_container = QFrame()
        white_container.setObjectName("WhiteContainer")
        white_layout = QVBoxLayout(white_container)
        white_layout.setContentsMargins(20, 20, 20, 20)
        white_layout.setSpacing(15)

        # Панель выбора языков
        lang_layout = QHBoxLayout()
        self.src_lang_combo = QComboBox()
        self.src_lang_combo.addItems(["Автоопределение", "Английский", "Русский", "Японский", "Китайский"])
        
        self.tgt_lang_combo = QComboBox()
        self.tgt_lang_combo.addItems(["Русский", "Английский", "Японский", "Китайский"])

        self.swap_btn = QPushButton("⇄")
        self.swap_btn.setObjectName("SwapButton") 
        self.swap_btn.setFixedSize(35, 35)
        self.swap_btn.clicked.connect(self.swap_languages)

        lang_layout.addWidget(self.src_lang_combo)
        lang_layout.addWidget(self.swap_btn)
        lang_layout.addWidget(self.tgt_lang_combo)
        white_layout.addLayout(lang_layout)

        # Кнопка включения/выключения автоперевода
        self.auto_btn = QPushButton("Автоперевод области: ВЫКЛ")
        self.auto_btn.setCheckable(True)
        self.auto_btn.setStyleSheet("""
            QPushButton { background-color: #d8d8d8; border-radius: 10px; padding: 10px; font-weight: bold; color: #333;}
            QPushButton:checked { background-color: #4caf50; color: white; }
        """)
        self.auto_btn.clicked.connect(self.toggle_auto_mode)
        white_layout.addWidget(self.auto_btn)

        history_title = QLabel("История")
        history_title.setObjectName("HistoryTitle")
        history_title.setAlignment(Qt.AlignCenter)
        white_layout.addWidget(history_title)

        # Область вывода истории (QScrollArea)
        self.history_scroll = QScrollArea()
        self.history_scroll.setWidgetResizable(True) 
        self.history_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.history_scroll.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
        """)

        self.history_content = QWidget()
        self.history_content.setStyleSheet("background-color: transparent;")
        self.history_layout = QVBoxLayout(self.history_content)
        self.history_layout.setContentsMargins(0, 0, 15, 0) 
        self.history_layout.setSpacing(12)
        self.history_layout.setAlignment(Qt.AlignTop) 

        self.history_scroll.setWidget(self.history_content)
        white_layout.addWidget(self.history_scroll)
        layout.addWidget(white_container)

        self.settings_btn = QPushButton("Настройки")
        self.settings_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))
        layout.addWidget(self.settings_btn)

        # ---> НОВОЕ: Обратная связь <---
        feedback_label = QLabel('<a href="mailto:testmir1@yandex.ru" style="color: #a4cbf2; text-decoration: none;">Обратная связь: testmir1@yandex.ru</a>')
        feedback_label.setAlignment(Qt.AlignCenter)
        feedback_label.setOpenExternalLinks(True) # Включаем кликабельность ссылки
        layout.addWidget(feedback_label)

    def setup_settings_page(self):
        layout = QVBoxLayout(self.page_settings)
        layout.setContentsMargins(0, 0, 0, 0)

        white_container = QFrame()
        white_container.setObjectName("WhiteContainer")
        white_layout = QVBoxLayout(white_container)
        white_layout.setContentsMargins(20, 20, 20, 20)

        self.back_btn = QPushButton("Меню")
        self.back_btn.setObjectName("BackButton")
        self.back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        
        top_btn_layout = QHBoxLayout()
        top_btn_layout.addStretch()
        top_btn_layout.addWidget(self.back_btn)
        top_btn_layout.addStretch()
        white_layout.addLayout(top_btn_layout)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(15)

        self.capture_input = QKeySequenceEdit(self)
        self.capture_input.setKeySequence(QKeySequence(self.config["capture_hotkey"]))
        self.capture_input.setStyleSheet("padding: 5px; border: 1px solid #ccc; border-radius: 5px; background: white;")
        
        self.close_input = QKeySequenceEdit(self)
        self.close_input.setKeySequence(QKeySequence(self.config["close_hotkey"]))
        self.close_input.setStyleSheet("padding: 5px; border: 1px solid #ccc; border-radius: 5px; background: white;")

        form_layout.addRow(QLabel("Выделение экрана:"), self.capture_input)
        form_layout.addRow(QLabel("Закрытие перевода:"), self.close_input)

        self.interval_input = QDoubleSpinBox(self)
        self.interval_input.setRange(0.5, 10.0) 
        self.interval_input.setSingleStep(0.5) 
        self.interval_input.setValue(self.config.get("auto_interval", 1.5))
        self.interval_input.setSuffix(" сек")
        self.interval_input.setStyleSheet("padding: 5px; border: 1px solid #ccc; border-radius: 5px; background: white;")
        
        form_layout.addRow(QLabel("Обновление автоперевода:"), self.interval_input)
        
        white_layout.addLayout(form_layout)

        # Кнопка сохранения
        self.save_settings_btn = QPushButton("Сохранить настройки")
        self.save_settings_btn.clicked.connect(self.apply_settings)
        white_layout.addWidget(self.save_settings_btn)

        # --->  Версия программы <---
        version_label = QLabel("Версия: 1.0.0")
        version_label.setAlignment(Qt.AlignCenter)
        version_label.setStyleSheet("color: #888888; font-size: 12px; margin-top: 10px;")
        white_layout.addWidget(version_label)

        white_layout.addStretch()
        layout.addWidget(white_container)


    def apply_settings(self):
        capture_key = self.capture_input.keySequence().toString().lower().replace("meta", "windows")
        close_key = self.close_input.keySequence().toString().lower().replace("meta", "windows")
        
        self.config["capture_hotkey"] = capture_key
        self.config["close_hotkey"] = close_key
        self.config["auto_interval"] = self.interval_input.value()
        
        self.save_config()
        self.setup_hotkeys()
        
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Information)
        msg.setWindowTitle("Успех")
        msg.setText("Настройки успешно сохранены!")
        msg.exec_()

    def setup_hotkeys(self):
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        keyboard.add_hotkey(self.config["capture_hotkey"], lambda: self.show_snipping_signal.emit())

    def toggle_auto_mode(self, checked):
        if checked:
            self.auto_btn.setText("Автоперевод области: ВКЛ")
            self.start_snipping()
        else:
            self.auto_btn.setText("Автоперевод области: ВЫКЛ")
            self.stop_auto_thread()
            if hasattr(self, 'overlay') and self.overlay is not None:
                self.overlay.close()

    def start_auto_thread(self):
        self.stop_auto_thread()
        self.auto_thread = AutoTranslatorThread(
            self.current_tess_lang, 
            self.current_src_code, self.current_tgt_code
        )
        self.auto_thread.update_signal.connect(self.update_overlay_text)
        self.auto_thread.start()

        self.auto_timer = QTimer(self)
        interval = self.config.get("auto_interval", 1.5)
        self.auto_timer.setInterval(int(interval * 1000))
        self.auto_timer.timeout.connect(self.capture_for_auto)
        self.auto_timer.start()

    def stop_auto_thread(self):
        if hasattr(self, 'auto_timer') and self.auto_timer.isActive():
            self.auto_timer.stop()
        if hasattr(self, 'auto_thread') and self.auto_thread is not None:
            self.auto_thread.stop()
            self.auto_thread = None

    def capture_for_auto(self):
        if not hasattr(self, 'overlay') or not self.overlay.isVisible():
            return

        # Микро-мерцание оверлея для захвата чистого фона под ним
        self.overlay.setWindowOpacity(0.0)
        QApplication.processEvents() 
        
        bbox = (self.current_rect.x(), self.current_rect.y(),
                self.current_rect.x() + self.current_rect.width(),
                self.current_rect.y() + self.current_rect.height())
        img = ImageGrab.grab(bbox)
        
        self.overlay.setWindowOpacity(1.0)
        
        if hasattr(self, 'auto_thread') and self.auto_thread is not None:
            self.auto_thread.image_queue.put(img)

    def update_capture_rect(self, new_rect):
        self.current_rect = new_rect

    def update_overlay_text(self, text):
        if hasattr(self, 'overlay') and self.overlay.isVisible():
            self.overlay.update_text(text)

    def stop_auto_translation_from_overlay(self):
        if hasattr(self, 'auto_btn') and self.auto_btn.isChecked():
            self.auto_btn.setChecked(False)
            self.toggle_auto_mode(False)    

    def swap_languages(self):
        src_idx = self.src_lang_combo.currentIndex()
        tgt_idx = self.tgt_lang_combo.currentIndex()
        self.src_lang_combo.setCurrentIndex(tgt_idx)
        self.tgt_lang_combo.setCurrentIndex(src_idx)

    def loadHistory(self):
        for i in reversed(range(self.history_layout.count())):
            widget = self.history_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        records = self.db.get_history()

        for record in records:
            src, tgt, orig, trans = record
            
            card = QFrame()
            card.setStyleSheet("""
                QFrame {
                    background-color: #f0f0f0;
                    border-radius: 12px;
                }
            """)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(15, 12, 15, 12)
            card_layout.setSpacing(6)
            
            orig_label = QLabel(orig)
            orig_label.setWordWrap(True)
            orig_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            orig_label.setCursor(Qt.IBeamCursor)
            orig_label.setStyleSheet("color: #666; font-size: 12px; font-style: italic; border: none;")
            
            trans_label = QLabel(trans)
            trans_label.setWordWrap(True)
            trans_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            trans_label.setCursor(Qt.IBeamCursor)
            trans_label.setStyleSheet("color: #111; font-size: 14px; font-weight: 600; border: none;")
            
            card_layout.addWidget(orig_label)
            card_layout.addWidget(trans_label)
            
            self.history_layout.addWidget(card)

    def start_snipping(self):
        self.hide() 
        QTimer.singleShot(200, self.show_snipping_widget)

    def show_snipping_widget(self):
        self.snipping_widget = SnippingWidget()
        self.snipping_widget.on_snippet_completed.connect(self.process_snippet)
        self.snipping_widget.show()

    def process_snippet(self, image_path, rect):
        img = None
        try:
            img = Image.open(image_path)
            
            src_lang = self.src_lang_combo.currentText()
            tgt_lang = self.tgt_lang_combo.currentText()
            
            # Маппинг языков для Tesseract OCR
            lang_map_ocr = {
                "Английский": "eng", 
                "Русский": "rus", 
                "Японский": "jpn",
                "Китайский": "chi_sim"
            }
            
            if src_lang == "Автоопределение":
                tess_lang = "eng+rus+jpn+chi_sim"
            else:
                primary_lang = lang_map_ocr.get(src_lang, "eng")
                tess_lang = primary_lang if primary_lang == "eng" else f"{primary_lang}+eng"
            
            text = pytesseract.image_to_string(img, lang=tess_lang).strip()
            
            if text:
                # Маппинг языков для GoogleTranslator
                lang_map_trans = {
                    "Автоопределение": "auto",
                    "Английский": "en", 
                    "Русский": "ru", 
                    "Японский": "ja",
                    "Китайский": "zh-CN"
                }
                source_code = lang_map_trans.get(src_lang, "auto")
                target_code = lang_map_trans.get(tgt_lang, "ru")

                self.current_rect = rect
                self.current_tess_lang = tess_lang
                self.current_src_code = source_code
                self.current_tgt_code = target_code
                
                translator = GoogleTranslator(source=source_code, target=target_code)
                translated_text = translator.translate(text)
                
                self.db.add_translation(src_lang, tgt_lang, text, translated_text)
                self.loadHistory() 
                
                is_auto = hasattr(self, 'auto_btn') and self.auto_btn.isChecked()
                
                self.overlay = OverlayWidget(rect, translated_text, self.config["close_hotkey"])
                
                self.overlay.close_signal.connect(self.stop_auto_translation_from_overlay)
                self.overlay.geometry_changed_signal.connect(self.update_capture_rect)
                self.overlay.show()
                
                if is_auto:
                    self.start_auto_thread()
        except Exception as e:
            print(f"Ошибка обработки: {e}")

        finally:
            # Сначала обязательно закрываем файл, иначе Windows не даст его удалить
            if img is not None:
                img.close()
            
            # Затем бесследно удаляем файл с диска
            if os.path.exists(image_path):
                try:
                    os.remove(image_path)
                    print("Временный файл скриншота успешно удален.")
                except Exception as ex:
                    print(f"Не удалось удалить файл: {ex}")


# ==========================================
# Класс: Виджет выделения области экрана
# ==========================================
class SnippingWidget(QWidget):
    on_snippet_completed = pyqtSignal(str, QRect)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setCursor(Qt.CrossCursor)
        
        self.begin = QPoint()
        self.end = QPoint()
        self.is_drawing = False

        screen = QApplication.primaryScreen()
        self.original_screenshot = screen.grabWindow(0)
        self.showFullScreen()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.original_screenshot)

        overlay_color = QColor(0, 0, 0, 120)
        painter.fillRect(self.rect(), overlay_color)

        if self.is_drawing:
            rect = QRect(self.begin, self.end).normalized()
            painter.drawPixmap(rect, self.original_screenshot, rect)
            painter.setPen(QPen(Qt.white, 2))
            painter.drawRect(rect)

    def mousePressEvent(self, event):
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
        if event.button() == Qt.LeftButton:
            self.is_drawing = False
            rect = QRect(self.begin, self.end).normalized()
            
            cropped_pixmap = self.original_screenshot.copy(rect)
            temp_path = "temp_snippet.png"
            cropped_pixmap.save(temp_path)
            
            self.close()
            self.on_snippet_completed.emit(temp_path, rect)

# ==========================================
# Класс: Окно вывода перевода (Оверлей)
# ==========================================
class OverlayWidget(QFrame):
    close_signal = pyqtSignal()
    geometry_changed_signal = pyqtSignal(QRect)

    def __init__(self, rect, text, close_hotkey="esc"):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setObjectName("OverlayWidget")
        self.setStyleSheet("#OverlayWidget { background-color: transparent; }")

        self.TITLE_HEIGHT = 25
        
        adjusted_rect = QRect(rect.x(), rect.y() - self.TITLE_HEIGHT, rect.width(), rect.height() + self.TITLE_HEIGHT)
        self.setGeometry(adjusted_rect)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Панель для перетаскивания окна (Title Bar)
        self.title_bar = QFrame()
        self.title_bar.setFixedHeight(self.TITLE_HEIGHT)
        self.title_bar.setStyleSheet("background-color: rgba(0, 0, 0, 160); border-top-left-radius: 8px; border-top-right-radius: 8px;")
        title_layout = QHBoxLayout(self.title_bar)
        title_layout.setContentsMargins(10, 0, 10, 0)
        
        self.hint_label = QLabel("Тяни за шапку | Уголок внизу ↘")
        self.hint_label.setStyleSheet("color: #a6a6a6; font-size: 11px; border: none; background: transparent;")
        title_layout.addWidget(self.hint_label)
        
        layout.addWidget(self.title_bar)

        # Основной текстовый блок перевода
        self.label = QLabel(text)
        self.label.setStyleSheet("""
            background-color: rgba(0, 0, 0, 220); 
            color: #ffffff;
            border-bottom-left-radius: 8px;
            border-bottom-right-radius: 8px;
            padding: 10px;
            font-size: 15px;
            font-weight: 500;
        """)
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.label.setCursor(Qt.IBeamCursor)
        layout.addWidget(self.label)

        # Уголок для изменения размеров окна (QSizeGrip)
        self.size_grip = QSizeGrip(self)
        self.size_grip.setStyleSheet("background-color: transparent;")
        self.size_grip.resize(20, 20)

        self.close_signal.connect(self.close)
        self.hotkey_hook = keyboard.add_hotkey(close_hotkey, lambda: self.close_signal.emit())

        self._moving = False
        self._drag_start_pos = QPoint()

    def resizeEvent(self, event):
        self.size_grip.move(self.width() - 20, self.height() - 20)
        super().resizeEvent(event)
        self.emit_new_geometry()

    def update_text(self, new_text):
        self.label.setText(new_text)

    def closeEvent(self, event):
        try:
            keyboard.remove_hotkey(self.hotkey_hook)
        except Exception:
            pass
        super().closeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.title_bar.geometry().contains(event.pos()):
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
            self.emit_new_geometry()
        super().mouseReleaseEvent(event)
        
    def emit_new_geometry(self):
        real_rect = QRect(self.x(), self.y() + self.TITLE_HEIGHT, self.width(), self.height() - self.TITLE_HEIGHT)
        self.geometry_changed_signal.emit(real_rect)


# ==========================================
# Точка входа в приложение
# ==========================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = TranslatorApp()
    window.show()
    sys.exit(app.exec_())