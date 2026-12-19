from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.database import DatabaseManager
from app.models import User
from app.security import validate_password_strength


class ProfileDialog(QDialog):
    """Личный кабинет пользователя: профиль, смена пароля и статистика."""

    profile_updated_signal = pyqtSignal(object)  # User

    def __init__(self, db: DatabaseManager, user: User, parent=None):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.setWindowTitle(f"Личный кабинет - {user.full_name}")
        self.resize(620, 500)
        self._init_ui()
        self._load_statistics()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        tabs = QTabWidget()

        # Вкладка 1: Данные профиля
        tab_info = QWidget()
        info_layout = QVBoxLayout(tab_info)
        info_layout.setContentsMargins(14, 14, 14, 14)
        info_layout.setSpacing(12)

        account_group = QGroupBox("Учётная запись")
        acc_form = QFormLayout(account_group)
        acc_form.setSpacing(8)
        acc_form.addRow(QLabel("Логин:"), QLabel(self.user.username))
        role_lbl = QLabel(self.user.role_name)
        role_lbl.setObjectName("RoleBadge")
        role_lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        role_row = QHBoxLayout()
        role_row.setContentsMargins(0, 0, 0, 0)
        role_row.addWidget(role_lbl)
        role_row.addStretch()
        acc_form.addRow(QLabel("Роль в системе:"), role_row)
        acc_form.addRow(QLabel("Дата регистрации:"), QLabel(self.user.created_at or "не указана"))
        acc_form.addRow(QLabel("Последний вход:"), QLabel(self.user.last_login or "не выполнялся"))
        info_layout.addWidget(account_group)

        edit_group = QGroupBox("Редактирование контактных данных")
        edit_form = QFormLayout(edit_group)
        edit_form.setSpacing(10)

        self.fullname_input = QLineEdit(self.user.full_name)
        edit_form.addRow(QLabel("Имя / ФИО:"), self.fullname_input)

        self.email_input = QLineEdit(self.user.email)
        edit_form.addRow(QLabel("Email:"), self.email_input)

        save_profile_btn = QPushButton("Сохранить изменения")
        save_profile_btn.setObjectName("PrimaryButton")
        save_profile_btn.setCursor(Qt.PointingHandCursor)
        save_profile_btn.clicked.connect(self._save_profile)
        edit_form.addRow(save_profile_btn)
        info_layout.addWidget(edit_group)
        info_layout.addStretch()

        tabs.addTab(tab_info, "Профиль")

        # Вкладка 2: Смена пароля
        tab_pwd = QWidget()
        pwd_layout = QVBoxLayout(tab_pwd)
        pwd_layout.setContentsMargins(14, 14, 14, 14)

        pwd_group = QGroupBox("Изменение пароля")
        pwd_form = QFormLayout(pwd_group)
        pwd_form.setSpacing(10)

        self.old_pwd_input = QLineEdit()
        self.old_pwd_input.setEchoMode(QLineEdit.Password)
        pwd_form.addRow(QLabel("Текущий пароль:"), self.old_pwd_input)

        self.new_pwd_input = QLineEdit()
        self.new_pwd_input.setEchoMode(QLineEdit.Password)
        self.new_pwd_input.setPlaceholderText("Минимум 6 символов, буквы и цифры")
        pwd_form.addRow(QLabel("Новый пароль:"), self.new_pwd_input)

        self.confirm_pwd_input = QLineEdit()
        self.confirm_pwd_input.setEchoMode(QLineEdit.Password)
        pwd_form.addRow(QLabel("Повтор пароля:"), self.confirm_pwd_input)

        change_pwd_btn = QPushButton("Обновить пароль")
        change_pwd_btn.setObjectName("PrimaryButton")
        change_pwd_btn.setCursor(Qt.PointingHandCursor)
        change_pwd_btn.clicked.connect(self._change_password)
        pwd_form.addRow(change_pwd_btn)

        pwd_layout.addWidget(pwd_group)
        pwd_layout.addStretch()
        tabs.addTab(tab_pwd, "Безопасность")

        # Вкладка 3: Персональная статистика
        tab_stats = QWidget()
        stats_layout = QVBoxLayout(tab_stats)
        stats_layout.setContentsMargins(14, 14, 14, 14)
        stats_layout.setSpacing(10)

        self.stats_summary_label = QLabel()
        self.stats_summary_label.setWordWrap(True)
        stats_layout.addWidget(self.stats_summary_label)

        stats_layout.addWidget(QLabel("Распределение переводов по языковым парам:"))
        self.pairs_table = QTableWidget(0, 2)
        self.pairs_table.setHorizontalHeaderLabels(["Языковое направление", "Количество переводов"])
        self.pairs_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.pairs_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.pairs_table.setAlternatingRowColors(True)
        self.pairs_table.verticalHeader().setVisible(False)
        stats_layout.addWidget(self.pairs_table, 1)

        tabs.addTab(tab_stats, "Моя статистика")
        root.addWidget(tabs, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        footer.addWidget(close_btn)
        root.addLayout(footer)

    def _save_profile(self) -> None:
        full_name = self.fullname_input.text().strip()
        email = self.email_input.text().strip()
        if len(full_name) < 2:
            QMessageBox.warning(self, "Профиль", "Имя должно содержать не менее 2 символов.")
            return
        updated = self.db.update_user_profile(self.user.id, full_name, email)
        if updated:
            self.user = updated
            self.profile_updated_signal.emit(updated)
            QMessageBox.information(self, "Профиль", "Данные личного кабинета успешно обновлены.")

    def _change_password(self) -> None:
        old_p = self.old_pwd_input.text()
        new_p = self.new_pwd_input.text()
        conf_p = self.confirm_pwd_input.text()

        ok, err = validate_password_strength(new_p)
        if not ok:
            QMessageBox.warning(self, "Смена пароля", err)
            return
        if new_p != conf_p:
            QMessageBox.warning(self, "Смена пароля", "Новый пароль и подтверждение не совпадают.")
            return

        ok_change, err_change = self.db.change_password(self.user.id, old_p, new_p)
        if not ok_change:
            QMessageBox.warning(self, "Смена пароля", err_change)
            return

        self.old_pwd_input.clear()
        self.new_pwd_input.clear()
        self.confirm_pwd_input.clear()
        QMessageBox.information(self, "Смена пароля", "Пароль успешно изменён.")

    def _load_statistics(self) -> None:
        st = self.db.get_user_statistics(self.user.id)
        self.stats_summary_label.setText(
            f"Всего переводов: {st.total_translations}  |  "
            f"Избранных: {st.favorite_translations}  |  "
            f"Проверенных: {st.verified_translations}\n"
            f"С экрана: {st.screen_translations}  |  Из файлов: {st.file_translations}  |  "
            f"Символов переведено: {st.total_chars_translated}\n"
            f"Среднее время OCR: {st.avg_ocr_ms:.1f} мс  |  "
            f"Среднее время перевода: {st.avg_translate_ms:.1f} мс"
        )
        self.pairs_table.setRowCount(len(st.language_pairs))
        for row_idx, (pair, cnt) in enumerate(st.language_pairs.items()):
            self.pairs_table.setItem(row_idx, 0, QTableWidgetItem(pair))
            self.pairs_table.setItem(row_idx, 1, QTableWidgetItem(str(cnt)))
