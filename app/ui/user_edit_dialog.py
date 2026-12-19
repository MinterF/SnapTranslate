from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app.constants import ROLE_ADMIN, ROLE_LABELS, ROLE_LINGUIST, ROLE_USER
from app.models import User
from app.security import validate_password_strength, validate_username


class UserEditDialog(QDialog):
    """Диалог создания пользователя или изменения его роли, статуса и пароля."""

    def __init__(self, target_user: Optional[User] = None, parent=None):
        super().__init__(parent)
        self.target_user = target_user
        self.setWindowTitle(
            f"Редактирование пользователя: {target_user.username}"
            if target_user
            else "Создание нового пользователя"
        )
        self.setFixedWidth(440)
        self._init_ui()
        if target_user:
            self._populate(target_user)

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Логин (латиница, от 3 символов)")
        if self.target_user is not None:
            self.username_input.setReadOnly(True)
        form.addRow(QLabel("Логин*:"), self.username_input)

        self.fullname_input = QLineEdit()
        self.fullname_input.setPlaceholderText("ФИО или отображаемое имя")
        form.addRow(QLabel("Имя / ФИО*:"), self.fullname_input)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("user@domain.local")
        form.addRow(QLabel("Email:"), self.email_input)

        self.role_combo = QComboBox()
        for code in (ROLE_ADMIN, ROLE_LINGUIST, ROLE_USER):
            self.role_combo.addItem(ROLE_LABELS[code], code)
        self.role_combo.setCurrentIndex(2)
        form.addRow(QLabel("Роль*:"), self.role_combo)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        if self.target_user is not None:
            self.password_input.setPlaceholderText("Оставьте пустым, чтобы не менять пароль")
        else:
            self.password_input.setPlaceholderText("Минимум 6 символов, буквы и цифры")
        form.addRow(QLabel("Пароль:"), self.password_input)

        self.active_check = QCheckBox("Учётная запись активна (доступ разрешён)")
        self.active_check.setChecked(True)
        form.addRow(QLabel(""), self.active_check)

        root.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("Сохранить")
        save_btn.setObjectName("PrimaryButton")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.clicked.connect(self._validate_and_accept)
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)

    def _populate(self, user: User) -> None:
        self.username_input.setText(user.username)
        self.fullname_input.setText(user.full_name)
        self.email_input.setText(user.email)
        idx = self.role_combo.findData(user.role_code)
        if idx >= 0:
            self.role_combo.setCurrentIndex(idx)
        self.active_check.setChecked(user.is_active)

    def _validate_and_accept(self) -> None:
        if self.target_user is None:
            ok_u, err_u = validate_username(self.username_input.text())
            if not ok_u:
                QMessageBox.warning(self, "Проверка логина", err_u)
                return

        if len(self.fullname_input.text().strip()) < 2:
            QMessageBox.warning(self, "Проверка данных", "Укажите имя пользователя.")
            return

        pwd = self.password_input.text()
        if self.target_user is None or pwd.strip():
            ok_p, err_p = validate_password_strength(pwd)
            if not ok_p:
                QMessageBox.warning(self, "Проверка пароля", err_p)
                return

        self.accept()

    def get_values(self) -> dict:
        return {
            "username": self.username_input.text().strip(),
            "full_name": self.fullname_input.text().strip(),
            "email": self.email_input.text().strip(),
            "role_code": self.role_combo.currentData(),
            "password": self.password_input.text(),
            "is_active": self.active_check.isChecked(),
        }
