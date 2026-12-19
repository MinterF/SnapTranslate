from PyQt5.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QPushButton,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
)

from app import __app_name__, __version__
from app.constants import DEFAULT_ACCOUNTS, OCR_ENGINE_LABEL, ROLE_LABELS, TRANSLATOR_BACKEND_LABEL


class HelpDialog(QDialog):
    """Справка по системе: руководство, горячие клавиши, роли, архитектура и сведения о программе."""

    def __init__(self, capture_hotkey: str = "f1", close_hotkey: str = "esc", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Справка по системе - {__app_name__}")
        self.resize(740, 520)
        self._init_ui(capture_hotkey.upper(), close_hotkey.upper())

    def _make_browser(self, html: str) -> QTextBrowser:
        tb = QTextBrowser()
        tb.setOpenExternalLinks(True)
        tb.setHtml(html)
        return tb

    def _init_ui(self, capture_hk: str, close_hk: str) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        tabs = QTabWidget()

        guide_html = f"""
        <h3>Руководство пользователя</h3>
        <p><b>{__app_name__}</b> предназначен для оперативного распознавания текста с произвольной
        области экрана или изображений на диске с последующим нейронным машинным переводом.</p>
        <ol>
          <li>Выберите исходный язык (или «Автоопределение») и целевой язык на главной панели.</li>
          <li>Нажмите кнопку <b>«Выделить область экрана»</b> или глобальную клавишу <b>{capture_hk}</b>.</li>
          <li>Выделите прямоугольную область левой кнопкой мыши (отмена: <b>Esc</b> или правая кнопка мыши).</li>
          <li>Результат отобразится поверх выделенной области в окне-оверлее и автоматически сохранится в БД.</li>
          <li>Для перевода готовых скриншотов и сканов используйте <b>Файл → Перевод изображения с диска</b>.</li>
          <li>Для выгрузки результатов в Word или Excel откройте <b>Файл → Экспорт отчёта (.docx / .xlsx)</b>.</li>
        </ol>
        """
        tabs.addTab(self._make_browser(guide_html), "Руководство")

        hotkeys_html = f"""
        <h3>Горячие клавиши и управление</h3>
        <ul>
          <li><b>{capture_hk}</b> - запуск режима выделения области экрана (глобально из любого окна).</li>
          <li><b>{close_hk}</b> - закрытие активного оверлея с переводом.</li>
          <li><b>Esc / Правая кнопка мыши</b> - отмена выделения области экрана.</li>
          <li><b>Перетаскивание шапки оверлея</b> - перемещение окна перевода по экрану.</li>
          <li><b>Правый нижний уголок оверлея</b> - изменение размеров окна перевода.</li>
        </ul>
        <p>Изменить комбинации горячих клавиш можно в разделе <b>Кабинет → Настройки приложения</b>.</p>
        """
        tabs.addTab(self._make_browser(hotkeys_html), "Горячие клавиши")

        accounts_rows = "".join(
            f"<tr><td><b>{ROLE_LABELS[role]}</b></td><td><code>{login}</code></td><td><code>{pwd}</code></td></tr>"
            for login, pwd, _name, role, _email in DEFAULT_ACCOUNTS
        )
        roles_html = f"""
        <h3>Ролевая модель доступа</h3>
        <ul>
          <li><b>Администратор:</b> полный доступ, управление пользователями и ролями, журнал аудита, резервное копирование и восстановление БД, экспорт по всем пользователям.</li>
          <li><b>Лингвист-редактор:</b> ведение терминологического глоссария (добавление, редактирование, импорт CSV), проверка переводов, экспорт отчётов.</li>
          <li><b>Пользователь:</b> экранный перевод, перевод изображений с диска, личная история и избранное, просмотр глоссария, личный кабинет и экспорт своих данных.</li>
        </ul>
        <h4>Предустановленные учётные записи</h4>
        <table border="1" cellspacing="0" cellpadding="6">
          <tr><th>Роль</th><th>Логин</th><th>Пароль</th></tr>
          {accounts_rows}
        </table>
        """
        tabs.addTab(self._make_browser(roles_html), "Роли и доступ")

        arch_html = f"""
        <h3>Архитектура алгоритмов и данных</h3>
        <ul>
          <li><b>Предобработка изображения:</b> масштабирование мелких областей (LANCZOS x2), усиление контраста и резкости, перевод в градации серого и адаптивная инверсия тёмного фона.</li>
          <li><b>Распознавание текста (OCR):</b> <b>{OCR_ENGINE_LABEL}</b> (рекуррентная нейронная сеть LSTM, <code>--oem 1</code>) с расчётом средней уверенности распознавания слов.</li>
          <li><b>Машинный перевод:</b> <b>{TRANSLATOR_BACKEND_LABEL}</b> + постобработка по утверждённому терминологическому глоссарию.</li>
          <li><b>Хранение данных:</b> реляционная СУБД <b>SQLite</b> (10 нормализованных таблиц: <code>roles</code>, <code>users</code>, <code>translations</code>, <code>glossary</code>, <code>audit_log</code>, <code>languages</code>, <code>glossary_categories</code>, <code>translation_tags</code>, <code>translation_tag_links</code>, <code>user_settings</code> с внешними ключами и индексами).</li>
          <li><b>Безопасность:</b> пароли хранятся в виде PBKDF2-HMAC-SHA256 хешей с индивидуальной криптостойкой солью.</li>
        </ul>
        """
        tabs.addTab(self._make_browser(arch_html), "Архитектура")

        about_html = f"""
        <h3>О программе</h3>
        <p><b>Название:</b> {__app_name__}</p>
        <p><b>Версия:</b> {__version__}</p>
        <p><b>Автор:</b> Мирнов Денис Петрович</p>
        <p><b>Тема ВКР:</b> Разработка приложения экранного переводчика с использованием нейросетевых алгоритмов распознавания и машинного перевода текста.</p>
        <p><b>Технологический стек:</b> Python 3.11, PyQt5, Tesseract 5 (LSTM), Google Translate API, SQLite, python-docx, openpyxl.</p>
        """
        tabs.addTab(self._make_browser(about_html), "О программе")

        root.addWidget(tabs, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        footer.addWidget(close_btn)
        root.addLayout(footer)
