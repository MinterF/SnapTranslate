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

from app.constants import ROLE_USER
from app.database import DatabaseManager
from app.security import validate_password_strength, validate_username


class RegisterDialog(QDialog):
    """Диалог регистрации нового пользователя."""

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.created_username: str = ""
        self.setWindowTitle("Регистрация пользователя")
        self.setFixedWidth(430)
        self._init_ui()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)

        card = QFrame()
        card.setObjectName("CardPanel")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        title = QLabel("Создание учётной записи")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        hint = QLabel("Новой учётной записи назначается базовая роль «Пользователь».")
        hint.setObjectName("MutedLabel")
        hint.setAlignment(Qt.AlignCenter)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        form = QFormLayout()
        form.setSpacing(10)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Латиница, цифры, _ . - (от 3 символов)")
        form.addRow(QLabel("Логин*:"), self.username_input)

        self.fullname_input = QLineEdit()
        self.fullname_input.setPlaceholderText("Например: Иванов Иван")
        form.addRow(QLabel("Имя / ФИО*:"), self.fullname_input)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("user@example.com (необязательно)")
        form.addRow(QLabel("Email:"), self.email_input)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Минимум 6 символов, буквы и цифры")
        form.addRow(QLabel("Пароль*:"), self.password_input)

        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(QLineEdit.Password)
        self.confirm_input.setPlaceholderText("Повторите пароль")
        form.addRow(QLabel("Повтор пароля*:"), self.confirm_input)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        create_btn = QPushButton("Зарегистрироваться")
        create_btn.setObjectName("PrimaryButton")
        create_btn.setCursor(Qt.PointingHandCursor)
        create_btn.clicked.connect(self._handle_register)
        btn_row.addWidget(create_btn, 1)

        layout.addLayout(btn_row)
        root.addWidget(card)

    def _handle_register(self) -> None:
        username = self.username_input.text().strip()
        full_name = self.fullname_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text()
        confirm = self.confirm_input.text()

        ok_user, err_user = validate_username(username)
        if not ok_user:
            QMessageBox.warning(self, "Проверка логина", err_user)
            return

        if len(full_name) < 2:
            QMessageBox.warning(self, "Проверка данных", "Укажите имя пользователя (не менее 2 символов).")
            return

        ok_pwd, err_pwd = validate_password_strength(password)
        if not ok_pwd:
            QMessageBox.warning(self, "Проверка пароля", err_pwd)
            return

        if password != confirm:
            QMessageBox.warning(self, "Проверка пароля", "Введённые пароли не совпадают.")
            return

        user, err = self.db.create_user(
            username=username,
            password=password,
            full_name=full_name,
            role_code=ROLE_USER,
            email=email,
        )
        if err or user is None:
            QMessageBox.warning(self, "Регистрация", err or "Не удалось создать пользователя.")
            return

        self.created_username = user.username
        QMessageBox.information(
            self,
            "Регистрация завершена",
            f"Учётная запись «{user.username}» успешно создана. Теперь вы можете войти в систему.",
        )
        self.accept()
