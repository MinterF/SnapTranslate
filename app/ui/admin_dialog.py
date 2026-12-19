from datetime import datetime
from typing import List

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.database import DatabaseManager
from app.models import AuditEntry, User
from app.ui.user_edit_dialog import UserEditDialog


class AdminDialog(QDialog):
    """
    Панель администратора: управление пользователями и ролями,
    журнал аудита, статистика и резервное копирование БД.
    """

    database_restored_signal = pyqtSignal()

    def __init__(self, db: DatabaseManager, actor: User, parent=None):
        super().__init__(parent)
        self.db = db
        self.actor = actor
        self._users: List[User] = []
        self._audit: List[AuditEntry] = []

        self.setWindowTitle("Панель администратора")
        self.resize(980, 580)
        self._init_ui()
        self._reload_all()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        tabs = QTabWidget()

        # Вкладка 1: Пользователи и роли
        tab_users = QWidget()
        u_layout = QVBoxLayout(tab_users)
        u_layout.setContentsMargins(12, 12, 12, 12)
        u_layout.setSpacing(10)

        u_bar = QHBoxLayout()
        self.user_search = QLineEdit()
        self.user_search.setPlaceholderText("Поиск пользователя по логину, имени или email...")
        self.user_search.textChanged.connect(self._load_users)
        u_bar.addWidget(self.user_search, 1)

        add_u_btn = QPushButton("+ Новый пользователь")
        add_u_btn.setObjectName("PrimaryButton")
        add_u_btn.setCursor(Qt.PointingHandCursor)
        add_u_btn.clicked.connect(self._create_user)
        u_bar.addWidget(add_u_btn)

        edit_u_btn = QPushButton("Изменить")
        edit_u_btn.clicked.connect(self._edit_user)
        u_bar.addWidget(edit_u_btn)

        del_u_btn = QPushButton("Удалить")
        del_u_btn.setObjectName("DangerButton")
        del_u_btn.clicked.connect(self._delete_user)
        u_bar.addWidget(del_u_btn)
        u_layout.addLayout(u_bar)

        self.users_table = QTableWidget(0, 7)
        self.users_table.setHorizontalHeaderLabels(
            ["ID", "Логин", "ФИО", "Роль", "Email", "Статус", "Последний вход"]
        )
        self.users_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.users_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.users_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.users_table.setAlternatingRowColors(True)
        self.users_table.verticalHeader().setVisible(False)
        u_hdr = self.users_table.horizontalHeader()
        u_hdr.setMinimumSectionSize(44)
        for col in (0, 1, 2, 3, 5, 6):
            u_hdr.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        u_hdr.setSectionResizeMode(4, QHeaderView.Stretch)
        self.users_table.doubleClicked.connect(self._edit_user)
        u_layout.addWidget(self.users_table, 1)

        tabs.addTab(tab_users, "Пользователи и роли")

        # Вкладка 2: Журнал аудита
        tab_audit = QWidget()
        a_layout = QVBoxLayout(tab_audit)
        a_layout.setContentsMargins(12, 12, 12, 12)
        a_layout.setSpacing(10)

        a_bar = QHBoxLayout()
        self.audit_search = QLineEdit()
        self.audit_search.setPlaceholderText("Фильтр по пользователю, событию или описанию...")
        self.audit_search.textChanged.connect(self._load_audit)
        a_bar.addWidget(self.audit_search, 1)

        refresh_a_btn = QPushButton("Обновить")
        refresh_a_btn.clicked.connect(self._load_audit)
        a_bar.addWidget(refresh_a_btn)
        a_layout.addLayout(a_bar)

        self.audit_table = QTableWidget(0, 4)
        self.audit_table.setHorizontalHeaderLabels(["Дата и время", "Пользователь", "Событие", "Подробности"])
        self.audit_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.audit_table.setAlternatingRowColors(True)
        self.audit_table.verticalHeader().setVisible(False)
        a_hdr = self.audit_table.horizontalHeader()
        a_hdr.setMinimumSectionSize(90)
        for col in (0, 1, 2):
            a_hdr.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        a_hdr.setSectionResizeMode(3, QHeaderView.Stretch)
        a_layout.addWidget(self.audit_table, 1)

        tabs.addTab(tab_audit, "Журнал аудита")

        # Вкладка 3: Обслуживание БД и статистика
        tab_db = QWidget()
        db_layout = QVBoxLayout(tab_db)
        db_layout.setContentsMargins(14, 14, 14, 14)
        db_layout.setSpacing(14)

        stats_group = QGroupBox("Сводная статистика системы")
        s_layout = QVBoxLayout(stats_group)
        self.sys_stats_label = QLabel()
        self.sys_stats_label.setWordWrap(True)
        s_layout.addWidget(self.sys_stats_label)
        db_layout.addWidget(stats_group)

        backup_group = QGroupBox("Резервное копирование и восстановление SQLite БД")
        b_layout = QVBoxLayout(backup_group)
        b_info = QLabel(
            f"Текущий файл базы данных: {self.db.db_path}\n"
            "Рекомендуется регулярно сохранять резервную копию перед массовыми изменениями."
        )
        b_info.setObjectName("MutedLabel")
        b_info.setWordWrap(True)
        b_layout.addWidget(b_info)

        b_btns = QHBoxLayout()
        backup_btn = QPushButton("Создать резервную копию БД...")
        backup_btn.setObjectName("PrimaryButton")
        backup_btn.setCursor(Qt.PointingHandCursor)
        backup_btn.clicked.connect(self._backup_db)
        b_btns.addWidget(backup_btn)

        restore_btn = QPushButton("Восстановить БД из файла...")
        restore_btn.setObjectName("DangerButton")
        restore_btn.setCursor(Qt.PointingHandCursor)
        restore_btn.clicked.connect(self._restore_db)
        b_btns.addWidget(restore_btn)
        b_btns.addStretch()
        b_layout.addLayout(b_btns)

        db_layout.addWidget(backup_group)
        db_layout.addStretch()

        tabs.addTab(tab_db, "База данных и статистика")
        root.addWidget(tabs, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        footer.addWidget(close_btn)
        root.addLayout(footer)

    def _reload_all(self) -> None:
        self._load_users()
        self._load_audit()
        self._load_system_stats()

    def _load_users(self) -> None:
        self._users = self.db.get_all_users(search=self.user_search.text())
        self.users_table.setRowCount(len(self._users))
        for row_idx, user in enumerate(self._users):
            vals = [
                str(user.id),
                user.username,
                user.full_name,
                user.role_name,
                user.email,
                "Активен" if user.is_active else "Заблокирован",
                user.last_login or "не выполнялся",
            ]
            for col_idx, v in enumerate(vals):
                self.users_table.setItem(row_idx, col_idx, QTableWidgetItem(v))

    def _load_audit(self) -> None:
        self._audit = self.db.get_audit_log(filter_text=self.audit_search.text(), limit=200)
        self.audit_table.setRowCount(len(self._audit))
        for row_idx, entry in enumerate(self._audit):
            vals = [entry.created_at, entry.username, entry.action, entry.details]
            for col_idx, v in enumerate(vals):
                self.audit_table.setItem(row_idx, col_idx, QTableWidgetItem(v))

    def _load_system_stats(self) -> None:
        st = self.db.get_system_statistics()
        roles_str = ", ".join(f"{name}: {cnt}" for name, cnt in st.users_by_role.items())
        self.sys_stats_label.setText(
            f"Всего пользователей: {st.total_users} (активных: {st.active_users})\n"
            f"Распределение по ролям: {roles_str}\n"
            f"Всего переводов в БД: {st.total_translations}\n"
            f"Терминов в глоссарии: {st.total_glossary_terms}\n"
            f"Записей в журнале аудита: {st.total_audit_events}"
        )

    def _selected_user(self) -> User | None:
        row = self.users_table.currentRow()
        if 0 <= row < len(self._users):
            return self._users[row]
        return None

    def _create_user(self) -> None:
        dlg = UserEditDialog(parent=self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            vals = dlg.get_values()
            user, err = self.db.create_user(
                username=vals["username"],
                password=vals["password"],
                full_name=vals["full_name"],
                role_code=vals["role_code"],
                email=vals["email"],
                actor=self.actor,
            )
            if err or user is None:
                QMessageBox.warning(self, "Создание пользователя", err or "Ошибка создания.")
                return
            self._reload_all()

    def _edit_user(self) -> None:
        target = self._selected_user()
        if target is None:
            QMessageBox.information(self, "Пользователи", "Выберите пользователя в таблице.")
            return
        dlg = UserEditDialog(target_user=target, parent=self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            vals = dlg.get_values()
            ok, err = self.db.admin_update_user(
                user_id=target.id,
                full_name=vals["full_name"],
                email=vals["email"],
                role_code=vals["role_code"],
                is_active=vals["is_active"],
                new_password=vals["password"],
                actor=self.actor,
            )
            if not ok:
                QMessageBox.warning(self, "Редактирование", err)
                return
            self._reload_all()

    def _delete_user(self) -> None:
        target = self._selected_user()
        if target is None:
            QMessageBox.information(self, "Пользователи", "Выберите пользователя для удаления.")
            return
        ans = QMessageBox.question(
            self,
            "Удаление пользователя",
            f"Удалить учётную запись «{target.username}» и всю связанную историю переводов?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            ok, err = self.db.admin_delete_user(target.id, self.actor)
            if not ok:
                QMessageBox.warning(self, "Удаление", err)
                return
            self._reload_all()

    def _backup_db(self) -> None:
        default_name = f"translator_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить резервную копию БД", default_name, "SQLite база данных (*.db)"
        )
        if not path:
            return
        try:
            self.db.backup_database(path, self.actor)
            self._reload_all()
            QMessageBox.information(self, "Резервное копирование", f"Копия БД сохранена:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка", f"Не удалось создать копию БД:\n{exc}")

    def _restore_db(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл резервной копии БД", "", "SQLite база данных (*.db)"
        )
        if not path:
            return
        ans = QMessageBox.question(
            self,
            "Восстановление БД",
            "Текущая база данных будет заменена выбранным файлом. Продолжить?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            return
        try:
            self.db.restore_database(path, self.actor)
            self._reload_all()
            self.database_restored_signal.emit()
            QMessageBox.information(self, "Восстановление", "База данных успешно восстановлена.")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка восстановления", str(exc))
