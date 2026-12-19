from datetime import datetime

from PyQt5.QtCore import QDate, Qt
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app.database import DatabaseManager
from app.exporters.docx_exporter import export_glossary_to_docx, export_translations_to_docx
from app.exporters.xlsx_exporter import export_glossary_to_xlsx, export_translations_to_xlsx
from app.models import User


class ExportDialog(QDialog):
    """
    Экспорт истории переводов и глоссария в Word (.docx) и Excel (.xlsx)
    с выбором состава данных и фильтрацией.
    """

    def __init__(self, db: DatabaseManager, user: User, parent=None):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.setWindowTitle("Формирование документов (.docx / .xlsx)")
        self.setFixedWidth(480)
        self._init_ui()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        doc_group = QGroupBox("Параметры документа")
        form = QFormLayout(doc_group)
        form.setSpacing(10)

        self.content_combo = QComboBox()
        self.content_combo.addItem("История переводов и статистика", "translations")
        self.content_combo.addItem("Терминологический глоссарий", "glossary")
        self.content_combo.currentIndexChanged.connect(self._toggle_filter_state)
        form.addRow(QLabel("Тип документа:"), self.content_combo)

        self.format_combo = QComboBox()
        self.format_combo.addItem("Microsoft Word (*.docx)", "docx")
        self.format_combo.addItem("Microsoft Excel (*.xlsx)", "xlsx")
        form.addRow(QLabel("Формат файла:"), self.format_combo)

        if self.user.is_admin:
            self.all_users_check = QCheckBox("Включить переводы всех пользователей системы")
            form.addRow(QLabel(""), self.all_users_check)
        else:
            self.all_users_check = None

        self.include_stats_check = QCheckBox("Включить блок сводной статистики")
        self.include_stats_check.setChecked(True)
        form.addRow(QLabel(""), self.include_stats_check)

        self.include_glossary_sheet_check = QCheckBox("Добавить лист «Глоссарий» (для Excel)")
        self.include_glossary_sheet_check.setChecked(True)
        form.addRow(QLabel(""), self.include_glossary_sheet_check)

        root.addWidget(doc_group)

        # Фильтры периода и избранного
        self.filter_group = QGroupBox("Фильтрация записей истории")
        f_form = QFormLayout(self.filter_group)
        f_form.setSpacing(10)

        self.use_dates_check = QCheckBox("Ограничить диапазон дат")
        self.use_dates_check.toggled.connect(self._toggle_date_inputs)
        f_form.addRow(self.use_dates_check)

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        self.date_from.setEnabled(False)
        f_form.addRow(QLabel("С даты:"), self.date_from)

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setEnabled(False)
        f_form.addRow(QLabel("По дату:"), self.date_to)

        self.only_fav_check = QCheckBox("Только избранные переводы (★)")
        f_form.addRow(self.only_fav_check)

        root.addWidget(self.filter_group)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        export_btn = QPushButton("Сформировать документ...")
        export_btn.setObjectName("PrimaryButton")
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.clicked.connect(self._run_export)
        btn_row.addWidget(export_btn)

        root.addLayout(btn_row)

    def _toggle_date_inputs(self, enabled: bool) -> None:
        self.date_from.setEnabled(enabled)
        self.date_to.setEnabled(enabled)

    def _toggle_filter_state(self) -> None:
        is_trans = self.content_combo.currentData() == "translations"
        self.filter_group.setEnabled(is_trans)
        self.include_stats_check.setEnabled(is_trans)
        self.include_glossary_sheet_check.setEnabled(is_trans)

    def _run_export(self) -> None:
        content_type = self.content_combo.currentData()
        fmt = self.format_combo.currentData()
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        default_name = f"report_{content_type}_{stamp}.{fmt}"
        file_filter = "Документ Word (*.docx)" if fmt == "docx" else "Таблица Excel (*.xlsx)"

        path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", default_name, file_filter)
        if not path:
            return

        try:
            if content_type == "glossary":
                terms = self.db.get_glossary_terms()
                if fmt == "docx":
                    export_glossary_to_docx(path, terms, self.user)
                else:
                    export_glossary_to_xlsx(path, terms)
            else:
                target_uid = None if (self.all_users_check and self.all_users_check.isChecked()) else self.user.id
                d_from = self.date_from.date().toString("yyyy-MM-dd") if self.use_dates_check.isChecked() else ""
                d_to = self.date_to.date().toString("yyyy-MM-dd") if self.use_dates_check.isChecked() else ""

                records = self.db.get_translations(
                    user_id=target_uid,
                    only_favorites=self.only_fav_check.isChecked(),
                    date_from=d_from,
                    date_to=d_to,
                    limit=1000,
                )
                stats = self.db.get_user_statistics(self.user.id) if self.include_stats_check.isChecked() else None

                if fmt == "docx":
                    export_translations_to_docx(path, records, self.user, stats=stats)
                else:
                    gl_terms = (
                        self.db.get_glossary_terms()
                        if self.include_glossary_sheet_check.isChecked()
                        else None
                    )
                    export_translations_to_xlsx(
                        path,
                        records,
                        self.user,
                        stats=stats,
                        glossary_terms=gl_terms,
                    )

            self.db.log_action(
                self.user.id,
                self.user.username,
                "EXPORT_REPORT",
                f"Сформирован документ ({content_type}, .{fmt}): {path}",
            )
            QMessageBox.information(self, "Документ сформирован", f"Отчёт успешно сохранён:\n{path}")
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка экспорта", f"Не удалось сформировать документ:\n{exc}")
