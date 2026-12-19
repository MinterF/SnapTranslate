import os
from typing import List, Optional

import keyboard
from PyQt5.QtCore import QRect, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app import __app_name__, __version__
from app.config import ConfigManager
from app.constants import (
    AUTO_LANG_NAME,
    ICON_PATH,
    SOURCE_LANGUAGE_NAMES,
    TARGET_LANGUAGE_NAMES,
)
from app.database import DatabaseManager
from app.models import TranslationRecord, User
from app.pipeline import PipelineOutput, TranslationWorker
from app.ui.admin_dialog import AdminDialog
from app.ui.export_dialog import ExportDialog
from app.ui.file_translate_dialog import FileTranslateDialog
from app.ui.glossary_dialog import GlossaryDialog
from app.ui.glossary_entry_dialog import GlossaryEntryDialog
from app.ui.help_dialog import HelpDialog
from app.ui.overlay_widget import OverlayWidget
from app.ui.profile_dialog import ProfileDialog
from app.ui.settings_dialog import SettingsDialog
from app.ui.snipping_widget import SnippingWidget
from app.ui.themes import get_theme_stylesheet
from app.ui.translation_detail_dialog import TranslationDetailDialog


class MainWindow(QMainWindow):
    """Главное окно экранного переводчика с меню управления и историей."""

    show_snipping_signal = pyqtSignal()

    def __init__(self, db: DatabaseManager, config_manager: ConfigManager, current_user: User):
        super().__init__()
        self.db = db
        self.config_manager = config_manager
        self.config = config_manager.data
        self.user = current_user
        self.switch_user_requested = False

        self.overlay: Optional[OverlayWidget] = None
        self.snipping_widget: Optional[SnippingWidget] = None
        self.worker: Optional[TranslationWorker] = None
        self._was_active_before_snip = False
        self._current_records: List[TranslationRecord] = []

        self.show_snipping_signal.connect(self.start_snipping)

        self._init_ui()
        self._setup_menubar()
        self._apply_theme(self.config.get("theme", "dark"))
        self.load_history()
        self.setup_hotkeys()

    # Построение интерфейса и панели меню
    def _init_ui(self) -> None:
        self.setWindowTitle(f"{__app_name__} v{__version__}")
        self.resize(620, 740)
        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 12, 16, 10)
        main_layout.setSpacing(12)

        # Верхняя строка: текущий пользователь, роль, смена темы
        top_bar = QHBoxLayout()
        top_bar.setSpacing(8)

        self.user_label = QLabel()
        self.user_label.setObjectName("SectionTitle")
        top_bar.addWidget(self.user_label)

        self.role_badge = QLabel()
        self.role_badge.setObjectName("RoleBadge")
        top_bar.addWidget(self.role_badge)
        top_bar.addStretch()

        self.theme_btn = QPushButton("Светлая тема")
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.clicked.connect(self.toggle_theme)
        top_bar.addWidget(self.theme_btn)

        main_layout.addLayout(top_bar)
        self._refresh_user_header()

        # Панель быстрого доступа к модулям
        quick_bar = QHBoxLayout()
        quick_bar.setSpacing(6)

        file_btn = QPushButton("Перевод файла")
        file_btn.setCursor(Qt.PointingHandCursor)
        file_btn.clicked.connect(self.open_file_translate)
        quick_bar.addWidget(file_btn)

        glossary_btn = QPushButton("Глоссарий")
        glossary_btn.setCursor(Qt.PointingHandCursor)
        glossary_btn.clicked.connect(self.open_glossary)
        quick_bar.addWidget(glossary_btn)

        export_btn = QPushButton("Экспорт отчета")
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.clicked.connect(self.open_export)
        quick_bar.addWidget(export_btn)

        profile_btn = QPushButton("Личный кабинет")
        profile_btn.setCursor(Qt.PointingHandCursor)
        profile_btn.clicked.connect(self.open_profile)
        quick_bar.addWidget(profile_btn)

        if self.user.is_admin:
            admin_btn = QPushButton("Админ-панель")
            admin_btn.setObjectName("PrimaryButton")
            admin_btn.setCursor(Qt.PointingHandCursor)
            admin_btn.clicked.connect(self.open_admin_panel)
            quick_bar.addWidget(admin_btn)

        main_layout.addLayout(quick_bar)

        # Основной контейнер переводчика и истории
        container = QFrame()
        container.setObjectName("MainContainer")
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(16, 16, 16, 16)
        c_layout.setSpacing(12)

        # Выбор языков
        lang_layout = QHBoxLayout()
        lang_layout.setSpacing(8)

        self.src_lang_combo = QComboBox()
        self.src_lang_combo.addItems(SOURCE_LANGUAGE_NAMES)
        saved_src = self.config.get("source_lang", AUTO_LANG_NAME)
        if saved_src in SOURCE_LANGUAGE_NAMES:
            self.src_lang_combo.setCurrentText(saved_src)
        self.src_lang_combo.currentTextChanged.connect(self._on_lang_changed)

        self.swap_btn = QPushButton("⇄")
        self.swap_btn.setFixedSize(36, 34)
        self.swap_btn.setCursor(Qt.PointingHandCursor)
        self.swap_btn.setToolTip("Поменять языки местами")
        self.swap_btn.clicked.connect(self.swap_languages)

        self.tgt_lang_combo = QComboBox()
        self.tgt_lang_combo.addItems(TARGET_LANGUAGE_NAMES)
        saved_tgt = self.config.get("target_lang", "Русский")
        if saved_tgt in TARGET_LANGUAGE_NAMES:
            self.tgt_lang_combo.setCurrentText(saved_tgt)
        self.tgt_lang_combo.currentTextChanged.connect(self._on_lang_changed)

        lang_layout.addWidget(self.src_lang_combo, 1)
        lang_layout.addWidget(self.swap_btn)
        lang_layout.addWidget(self.tgt_lang_combo, 1)
        c_layout.addLayout(lang_layout)

        # Главная кнопка захвата экрана
        self.capture_btn = QPushButton()
        self.capture_btn.setObjectName("PrimaryButton")
        self.capture_btn.setCursor(Qt.PointingHandCursor)
        self.capture_btn.clicked.connect(self.start_snipping)
        c_layout.addWidget(self.capture_btn)

        self.pipeline_info_label = QLabel()
        self.pipeline_info_label.setObjectName("MutedLabel")
        self.pipeline_info_label.setAlignment(Qt.AlignCenter)
        c_layout.addWidget(self.pipeline_info_label)
        self._refresh_pipeline_banner()

        # Заголовок истории + фильтры
        hist_header = QHBoxLayout()
        history_title = QLabel("История переводов")
        history_title.setObjectName("SectionTitle")
        hist_header.addWidget(history_title)
        hist_header.addStretch()

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("Все записи", "all")
        self.filter_combo.addItem("Избранные ★", "favorites")
        self.filter_combo.addItem("Только с экрана", "screen")
        self.filter_combo.addItem("Только из файлов", "file")
        self.filter_combo.currentIndexChanged.connect(lambda: self.load_history())
        hist_header.addWidget(self.filter_combo)

        self.clear_history_btn = QPushButton("Очистить")
        self.clear_history_btn.setObjectName("DangerButton")
        self.clear_history_btn.setCursor(Qt.PointingHandCursor)
        self.clear_history_btn.clicked.connect(self._confirm_clear_history)
        hist_header.addWidget(self.clear_history_btn)
        c_layout.addLayout(hist_header)

        # Поиск по истории
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по оригиналу, переводу или примечанию...")
        self.search_input.textChanged.connect(lambda: self.load_history())
        c_layout.addWidget(self.search_input)

        # Прокручиваемый список карточек
        self.history_scroll = QScrollArea()
        self.history_scroll.setWidgetResizable(True)
        self.history_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.history_content = QWidget()
        self.history_content.setStyleSheet("background-color: transparent;")
        self.history_layout = QVBoxLayout(self.history_content)
        self.history_layout.setContentsMargins(0, 0, 8, 0)
        self.history_layout.setSpacing(10)
        self.history_layout.setAlignment(Qt.AlignTop)

        self.history_scroll.setWidget(self.history_content)
        c_layout.addWidget(self.history_scroll, 1)

        main_layout.addWidget(container, 1)

        # Строка состояния
        self.status_bar = self.statusBar()
        self._update_status_bar()

    def _setup_menubar(self) -> None:
        """Создаёт верхнюю панель меню управления (6 основных разделов)."""
        menubar = self.menuBar()

        # 1. Файл
        menu_file = menubar.addMenu("Файл")
        act_open_img = QAction("Перевод изображения с диска...", self)
        act_open_img.setShortcut("Ctrl+O")
        act_open_img.triggered.connect(self.open_file_translate)
        menu_file.addAction(act_open_img)

        act_export = QAction("Экспорт отчёта (.docx / .xlsx)...", self)
        act_export.setShortcut("Ctrl+E")
        act_export.triggered.connect(self.open_export)
        menu_file.addAction(act_export)

        menu_file.addSeparator()

        act_switch = QAction("Сменить пользователя", self)
        act_switch.triggered.connect(self._request_switch_user)
        menu_file.addAction(act_switch)

        act_exit = QAction("Выход", self)
        act_exit.setShortcut("Ctrl+Q")
        act_exit.triggered.connect(self.close)
        menu_file.addAction(act_exit)

        # 2. Перевод
        menu_trans = menubar.addMenu("Перевод")
        act_snip = QAction("Выделить область экрана", self)
        act_snip.triggered.connect(self.start_snipping)
        menu_trans.addAction(act_snip)

        act_swap = QAction("Поменять языки местами", self)
        act_swap.triggered.connect(self.swap_languages)
        menu_trans.addAction(act_swap)

        menu_trans.addSeparator()

        act_favs = QAction("Показать только избранные", self)
        act_favs.triggered.connect(lambda: self.filter_combo.setCurrentIndex(1))
        menu_trans.addAction(act_favs)

        act_clear = QAction("Очистить мою историю", self)
        act_clear.triggered.connect(self._confirm_clear_history)
        menu_trans.addAction(act_clear)

        # 3. Словарь
        menu_dict = menubar.addMenu("Словарь")
        act_glossary = QAction("Терминологический глоссарий...", self)
        act_glossary.setShortcut("Ctrl+G")
        act_glossary.triggered.connect(self.open_glossary)
        menu_dict.addAction(act_glossary)

        act_add_term = QAction("Добавить термин...", self)
        act_add_term.setEnabled(self.user.can_edit_glossary)
        act_add_term.triggered.connect(self.open_quick_add_term)
        menu_dict.addAction(act_add_term)

        # 4. Кабинет и настройки
        menu_cabinet = menubar.addMenu("Кабинет")
        act_profile = QAction("Личный кабинет и статистика...", self)
        act_profile.triggered.connect(self.open_profile)
        menu_cabinet.addAction(act_profile)

        act_settings = QAction("Настройки приложения...", self)
        act_settings.setShortcut("Ctrl+,")
        act_settings.triggered.connect(self.open_settings)
        menu_cabinet.addAction(act_settings)

        act_theme = QAction("Переключить светлую/тёмную тему", self)
        act_theme.triggered.connect(self.toggle_theme)
        menu_cabinet.addAction(act_theme)

        # 5. Администрирование
        menu_admin = menubar.addMenu("Администрирование")
        act_admin = QAction("Панель администратора...", self)
        act_admin.setEnabled(self.user.is_admin)
        act_admin.triggered.connect(self.open_admin_panel)
        menu_admin.addAction(act_admin)

        # 6. Справка
        menu_help = menubar.addMenu("Справка")
        act_help = QAction("Справка по системе...", self)
        act_help.triggered.connect(self.open_help)
        menu_help.addAction(act_help)

        act_about = QAction("О программе", self)
        act_about.triggered.connect(self.open_about)
        menu_help.addAction(act_about)

    # Обновление состояния и темы
    def _refresh_user_header(self) -> None:
        self.user_label.setText(self.user.full_name)
        self.role_badge.setText(self.user.role_name)

    def _refresh_pipeline_banner(self) -> None:
        hotkey = (self.config.get("capture_hotkey") or "f1").upper()
        self.capture_btn.setText(f"Выделить область экрана ({hotkey})")
        gl_flag = "вкл" if self.config.get("apply_glossary", True) else "выкл"
        self.pipeline_info_label.setText(
            f"Tesseract 5 LSTM  |  Google Translate  |  Глоссарий: {gl_flag}"
        )

    def _update_status_bar(self) -> None:
        self.status_bar.showMessage(
            f"Пользователь: {self.user.username} ({self.user.role_name})  |  "
            f"Записей в выборке: {len(self._current_records)}  |  БД: SQLite"
        )

    def _apply_theme(self, theme_name: str) -> None:
        self.setStyleSheet(get_theme_stylesheet(theme_name))
        self.theme_btn.setText("Тёмная тема" if theme_name == "light" else "Светлая тема")

    def toggle_theme(self) -> None:
        new_theme = "light" if self.config.get("theme", "dark") == "dark" else "dark"
        self.config["theme"] = new_theme
        self.config_manager.save()
        self._apply_theme(new_theme)

    def _on_lang_changed(self) -> None:
        self.config["source_lang"] = self.src_lang_combo.currentText()
        self.config["target_lang"] = self.tgt_lang_combo.currentText()
        self.config_manager.save()

    def swap_languages(self) -> None:
        src_text = self.src_lang_combo.currentText()
        tgt_text = self.tgt_lang_combo.currentText()
        if src_text == AUTO_LANG_NAME:
            new_src = tgt_text
            new_tgt = "Английский" if tgt_text == "Русский" else "Русский"
        else:
            new_src = tgt_text
            new_tgt = src_text

        self.src_lang_combo.blockSignals(True)
        self.tgt_lang_combo.blockSignals(True)
        if new_src in SOURCE_LANGUAGE_NAMES:
            self.src_lang_combo.setCurrentText(new_src)
        if new_tgt in TARGET_LANGUAGE_NAMES:
            self.tgt_lang_combo.setCurrentText(new_tgt)
        self.src_lang_combo.blockSignals(False)
        self.tgt_lang_combo.blockSignals(False)
        self._on_lang_changed()

    def setup_hotkeys(self) -> None:
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        hotkey = self.config.get("capture_hotkey", "f1")
        if hotkey:
            try:
                keyboard.add_hotkey(hotkey, lambda: self.show_snipping_signal.emit())
            except Exception as exc:
                print(f"[Hotkeys] Ошибка регистрации '{hotkey}': {exc}")

    # История переводов
    def load_history(self) -> None:
        for i in reversed(range(self.history_layout.count())):
            item = self.history_layout.itemAt(i)
            widget = item.widget() if item else None
            if widget:
                widget.setParent(None)
                widget.deleteLater()

        mode = self.filter_combo.currentData()
        only_fav = mode == "favorites"
        src_type = mode if mode in ("screen", "file") else ""

        self._current_records = self.db.get_translations(
            user_id=self.user.id,
            search_query=self.search_input.text(),
            only_favorites=only_fav,
            source_type=src_type,
        )
        self._update_status_bar()

        if not self._current_records:
            empty = QLabel("Записи по заданному фильтру отсутствуют.")
            empty.setObjectName("MutedLabel")
            empty.setAlignment(Qt.AlignCenter)
            self.history_layout.addWidget(empty)
            return

        for rec in self._current_records:
            card = QFrame()
            card.setObjectName("HistoryCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 10, 12, 10)
            card_layout.setSpacing(5)

            top_row = QHBoxLayout()
            src_icon = "Экран" if rec.source_type == "screen" else "Файл"
            meta_parts = [f"{rec.source_lang} → {rec.target_lang}", src_icon]
            total_ms = rec.ocr_time_ms + rec.translate_time_ms
            if total_ms > 0:
                meta_parts.append(f"{int(total_ms)} мс")
            if rec.is_verified:
                meta_parts.append("Проверено ✓")
            meta_lbl = QLabel(" • ".join(meta_parts))
            meta_lbl.setObjectName("HistoryMeta")
            top_row.addWidget(meta_lbl, 1)

            fav_btn = QPushButton("★" if rec.is_favorite else "☆")
            fav_btn.setCursor(Qt.PointingHandCursor)
            fav_btn.setStyleSheet("padding: 2px 7px; font-size: 12px;")
            fav_btn.clicked.connect(lambda _=False, rid=rec.id: self._toggle_record_favorite(rid))
            top_row.addWidget(fav_btn)

            detail_btn = QPushButton("Подробнее")
            detail_btn.setCursor(Qt.PointingHandCursor)
            detail_btn.setStyleSheet("padding: 2px 8px; font-size: 11px;")
            detail_btn.clicked.connect(lambda _=False, r=rec: self._open_record_detail(r))
            top_row.addWidget(detail_btn)

            copy_btn = QPushButton("Копировать")
            copy_btn.setCursor(Qt.PointingHandCursor)
            copy_btn.setStyleSheet("padding: 2px 8px; font-size: 11px;")
            copy_btn.clicked.connect(lambda _=False, txt=rec.translated_text: QApplication.clipboard().setText(txt))
            top_row.addWidget(copy_btn)

            card_layout.addLayout(top_row)

            if rec.original_text:
                orig_label = QLabel(rec.original_text)
                orig_label.setObjectName("HistoryOrig")
                orig_label.setWordWrap(True)
                orig_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
                card_layout.addWidget(orig_label)

            trans_label = QLabel(rec.translated_text)
            trans_label.setObjectName("HistoryTrans")
            trans_label.setWordWrap(True)
            trans_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            card_layout.addWidget(trans_label)

            self.history_layout.addWidget(card)

    def _toggle_record_favorite(self, record_id: int) -> None:
        self.db.toggle_favorite(record_id)
        self.load_history()

    def _open_record_detail(self, record: TranslationRecord) -> None:
        dlg = TranslationDetailDialog(self.db, record, self.user, self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            self.load_history()

    def _confirm_clear_history(self) -> None:
        ans = QMessageBox.question(
            self,
            "Очистка истории",
            "Удалить всю вашу историю переводов?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            self.db.clear_user_history(self.user)
            self.load_history()

    # Захват экрана и асинхронный перевод
    def start_snipping(self) -> None:
        if self.overlay is not None:
            self.overlay.close()
            self.overlay = None

        self._was_active_before_snip = self.isVisible() and not self.isMinimized()
        if self._was_active_before_snip:
            self.showMinimized()

        QTimer.singleShot(200, self._show_snipping_widget)

    def _show_snipping_widget(self) -> None:
        self.snipping_widget = SnippingWidget()
        self.snipping_widget.on_snippet_completed.connect(self._process_snippet)
        self.snipping_widget.on_cancelled.connect(self._on_snip_cancelled)
        self.snipping_widget.show()
        self.snipping_widget.activateWindow()

    def _on_snip_cancelled(self) -> None:
        if self._was_active_before_snip:
            self.showNormal()
            self.raise_()
            self.activateWindow()

    def _process_snippet(self, pil_image, rect: QRect) -> None:
        close_key = self.config.get("close_hotkey", "esc")
        font_sz = int(self.config.get("overlay_font_size", 14))
        self.overlay = OverlayWidget(
            rect,
            "Распознавание и перевод...",
            close_hotkey=close_key,
            font_size=font_sz,
            source_image=pil_image,
        )
        self.overlay.favorite_toggled_signal.connect(self._toggle_record_favorite)
        self.overlay.show()

        if self.worker is not None and self.worker.isRunning():
            self.worker.quit()
            self.worker.wait(500)

        src_lang = self.src_lang_combo.currentText()
        tgt_lang = self.tgt_lang_combo.currentText()
        terms = self.db.get_glossary_terms(source_lang=src_lang, target_lang=tgt_lang)

        self.worker = TranslationWorker(
            image=pil_image,
            source_lang=src_lang,
            target_lang=tgt_lang,
            config=self.config,
            glossary_terms=terms,
            source_type="screen",
        )
        self.worker.status_signal.connect(self._on_worker_status)
        self.worker.finished_signal.connect(self._on_worker_finished)
        self.worker.error_signal.connect(self._on_worker_error)
        self.worker.start()

    def _on_worker_status(self, message: str) -> None:
        if self.overlay and self.overlay.isVisible():
            self.overlay.meta_label.setText(message)

    def _on_worker_finished(self, out: PipelineOutput) -> None:
        record_id = 0
        if out.original_text:
            record_id = self.db.add_translation(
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
                source_type="screen",
            )
            self.load_history()

        conf_pct = int(out.ocr_confidence * 100)
        gl_note = f" • Глоссарий ({len(out.applied_terms)})" if out.applied_terms else ""
        meta = (
            f"OCR {int(out.ocr_time_ms)} мс ({conf_pct}%) → "
            f"MT {int(out.translate_time_ms)} мс{gl_note}"
        )
        if self.overlay and self.overlay.isVisible():
            self.overlay.set_result(out.translated_text, meta_text=meta, record_id=record_id)

    def _on_worker_error(self, error_msg: str) -> None:
        if self.overlay and self.overlay.isVisible():
            self.overlay.set_error(error_msg)

    # Открытие дочерних окон
    def open_settings(self) -> None:
        dlg = SettingsDialog(self.config_manager, self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            self._apply_theme(self.config.get("theme", "dark"))
            self.setup_hotkeys()
            self._refresh_pipeline_banner()
            QMessageBox.information(self, "Настройки", "Настройки успешно применены.")

    def open_file_translate(self) -> None:
        dlg = FileTranslateDialog(
            db=self.db,
            user=self.user,
            config=self.config,
            default_src=self.src_lang_combo.currentText(),
            default_tgt=self.tgt_lang_combo.currentText(),
            parent=self,
        )
        dlg.setStyleSheet(self.styleSheet())
        dlg.translation_saved_signal.connect(self.load_history)
        dlg.exec_()

    def open_glossary(self) -> None:
        dlg = GlossaryDialog(self.db, self.user, self)
        dlg.setStyleSheet(self.styleSheet())
        dlg.exec_()

    def open_quick_add_term(self) -> None:
        if not self.user.can_edit_glossary:
            QMessageBox.warning(self, "Доступ ограничен", "Редактирование глоссария доступно ролям «Лингвист» и «Администратор».")
            return
        dlg = GlossaryEntryDialog(parent=self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            self.db.add_glossary_term(actor=self.user, **dlg.get_values())
            QMessageBox.information(self, "Глоссарий", "Термин успешно добавлен в глоссарий.")

    def open_profile(self) -> None:
        dlg = ProfileDialog(self.db, self.user, self)
        dlg.setStyleSheet(self.styleSheet())
        dlg.profile_updated_signal.connect(self._on_profile_updated)
        dlg.exec_()

    def _on_profile_updated(self, updated_user: User) -> None:
        self.user = updated_user
        self._refresh_user_header()
        self._update_status_bar()

    def open_admin_panel(self) -> None:
        if not self.user.is_admin:
            QMessageBox.warning(self, "Доступ запрещён", "Панель администратора доступна только роли «Администратор».")
            return
        dlg = AdminDialog(self.db, self.user, self)
        dlg.setStyleSheet(self.styleSheet())
        dlg.database_restored_signal.connect(self.load_history)
        dlg.exec_()

    def open_export(self) -> None:
        dlg = ExportDialog(self.db, self.user, self)
        dlg.setStyleSheet(self.styleSheet())
        dlg.exec_()

    def open_help(self) -> None:
        dlg = HelpDialog(
            capture_hotkey=self.config.get("capture_hotkey", "f1"),
            close_hotkey=self.config.get("close_hotkey", "esc"),
            parent=self,
        )
        dlg.setStyleSheet(self.styleSheet())
        dlg.exec_()

    def open_about(self) -> None:
        QMessageBox.information(
            self,
            "О программе",
            f"{__app_name__} v{__version__}\n\n"
            "Экранный переводчик с нейросетевыми алгоритмами\n"
            "распознавания текста (Tesseract 5 LSTM) и машинного перевода (Google NMT).\n"
            "Поддержка ролевой модели, терминологического глоссария,\n"
            "СУБД SQLite и формирования отчётов .docx / .xlsx.",
        )

    def _request_switch_user(self) -> None:
        self.switch_user_requested = True
        self.db.log_action(self.user.id, self.user.username, "LOGOUT", "Выход из учётной записи")
        self.close()

    def closeEvent(self, event) -> None:
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        if self.overlay is not None:
            self.overlay.close()
        event.accept()
