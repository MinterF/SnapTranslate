from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app import __app_name__, __version__
from app.database import DatabaseManager
from app.models import User
from app.ui.register_dialog import RegisterDialog


class LoginDialog(QDialog):
    """Окно входа пользователя в систему."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.authenticated_user: Optional[User] = None
        self.setWindowTitle(f"Вход в систему - {__app_name__} v{__version__}")
        self.setFixedWidth(430)
        self._init_ui()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        card = QFrame()
        card.setObjectName("CardPanel")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel(__app_name__)
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Выполните вход для доступа к истории, глоссарию и настройкам")
        subtitle.setObjectName("MutedLabel")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(10)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Введите логин (например: admin, linguist, user)")
        form.addRow(QLabel("Логин:"), self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.returnPressed.connect(self._handle_login)
        form.addRow(QLabel("Пароль:"), self.password_input)

        layout.addLayout(form)

        # Быстрая подстановка учётных данных для демо-аккаунтов
        demo_label = QLabel("Быстрый вход (демо):")
        demo_label.setObjectName("MutedLabel")
        layout.addWidget(demo_label)

        demo_row = QHBoxLayout()
        demo_row.setSpacing(6)
        for caption, login, pwd in (
            ("Администратор", "admin", "Admin123!"),
            ("Лингвист", "linguist", "Linguist123!"),
            ("Пользователь", "user", "User123!"),
        ):
            btn = QPushButton(caption)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("padding: 4px 8px; font-size: 11px;")
            btn.clicked.connect(lambda _=False, u=login, p=pwd: self._fill_credentials(u, p))
            demo_row.addWidget(btn)
        layout.addLayout(demo_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.register_btn = QPushButton("Регистрация")
        self.register_btn.setCursor(Qt.PointingHandCursor)
        self.register_btn.clicked.connect(self._open_register)
        btn_row.addWidget(self.register_btn)

        self.login_btn = QPushButton("Войти")
        self.login_btn.setObjectName("PrimaryButton")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.setDefault(True)
        self.login_btn.clicked.connect(self._handle_login)
        btn_row.addWidget(self.login_btn, 1)

        layout.addLayout(btn_row)
        root.addWidget(card)

    def _fill_credentials(self, login: str, password: str) -> None:
        self.username_input.setText(login)
        self.password_input.setText(password)
        self.login_btn.setFocus()

    def _handle_login(self) -> None:
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            QMessageBox.warning(self, "Авторизация", "Заполните поля «Логин» и «Пароль».")
            return

        user, error = self.db.authenticate(username, password)
        if error or user is None:
            QMessageBox.warning(self, "Ошибка входа", error or "Не удалось выполнить вход.")
            return

        self.authenticated_user = user
        self.accept()

    def _open_register(self) -> None:
        dlg = RegisterDialog(self.db, self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted and dlg.created_username:
            self.username_input.setText(dlg.created_username)
            self.password_input.clear()
            self.password_input.setFocus()
