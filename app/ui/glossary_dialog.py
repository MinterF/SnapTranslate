import csv
from typing import List

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from app.database import DatabaseManager
from app.models import GlossaryTerm, User
from app.ui.glossary_entry_dialog import GlossaryEntryDialog


class GlossaryDialog(QDialog):
    """
    Терминологический глоссарий.
    Редактирование доступно ролям «Администратор» и «Лингвист-редактор»;
    обычный «Пользователь» просматривает термины и применяет их при переводе.
    """

    def __init__(self, db: DatabaseManager, user: User, parent=None):
        super().__init__(parent)
        self.db = db
        self.user = user
        self._terms: List[GlossaryTerm] = []

        self.setWindowTitle("Терминологический глоссарий")
        self.resize(960, 540)
        self._init_ui()
        self._load_terms()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Словарь утверждённых терминов")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch()

        access_txt = (
            "Режим: редактирование"
            if self.user.can_edit_glossary
            else "Режим: только чтение (роль «Пользователь»)"
        )
        access_lbl = QLabel(access_txt)
        access_lbl.setObjectName("RoleBadge")
        header.addWidget(access_lbl)
        root.addLayout(header)

        # Поиск и действия
        bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по термину, переводу или категории...")
        self.search_input.textChanged.connect(self._load_terms)
        bar.addWidget(self.search_input, 1)

        if self.user.can_edit_glossary:
            add_btn = QPushButton("+ Добавить")
            add_btn.setObjectName("PrimaryButton")
            add_btn.setCursor(Qt.PointingHandCursor)
            add_btn.clicked.connect(self._add_term)
            bar.addWidget(add_btn)

            edit_btn = QPushButton("Изменить")
            edit_btn.clicked.connect(self._edit_selected)
            bar.addWidget(edit_btn)

            del_btn = QPushButton("Удалить")
            del_btn.setObjectName("DangerButton")
            del_btn.clicked.connect(self._delete_selected)
            bar.addWidget(del_btn)

            import_btn = QPushButton("Импорт CSV")
            import_btn.clicked.connect(self._import_csv)
            bar.addWidget(import_btn)

        export_btn = QPushButton("Экспорт CSV")
        export_btn.clicked.connect(self._export_csv)
        bar.addWidget(export_btn)

        root.addLayout(bar)

        # Таблица терминов
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Исходный термин", "Перевод", "Направление", "Категория", "Комментарий", "Автор"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        hdr = self.table.horizontalHeader()
        hdr.setMinimumSectionSize(70)
        for col in (0, 1, 2, 3, 5):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.Stretch)
        if self.user.can_edit_glossary:
            self.table.doubleClicked.connect(self._edit_selected)
        root.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.count_label = QLabel()
        self.count_label.setObjectName("MutedLabel")
        footer.addWidget(self.count_label)
        footer.addStretch()

        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.close)
        footer.addWidget(close_btn)
        root.addLayout(footer)

    def _load_terms(self) -> None:
        self._terms = self.db.get_glossary_terms(search_query=self.search_input.text())
        self.table.setRowCount(len(self._terms))
        for row_idx, term in enumerate(self._terms):
            values = [
                term.source_term,
                term.target_term,
                f"{term.source_lang} → {term.target_lang}",
                term.category,
                term.comment,
                term.author_name,
            ]
            for col_idx, val in enumerate(values):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(val))
        self.count_label.setText(f"Всего терминов: {len(self._terms)}")

    def _selected_term(self) -> GlossaryTerm | None:
        row = self.table.currentRow()
        if 0 <= row < len(self._terms):
            return self._terms[row]
        return None

    def _add_term(self) -> None:
        dlg = GlossaryEntryDialog(parent=self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            vals = dlg.get_values()
            self.db.add_glossary_term(actor=self.user, **vals)
            self._load_terms()

    def _edit_selected(self) -> None:
        term = self._selected_term()
        if term is None:
            QMessageBox.information(self, "Глоссарий", "Выберите термин для редактирования.")
            return
        dlg = GlossaryEntryDialog(term=term, parent=self)
        dlg.setStyleSheet(self.styleSheet())
        if dlg.exec_() == QDialog.Accepted:
            vals = dlg.get_values()
            self.db.update_glossary_term(term_id=term.id, actor=self.user, **vals)
            self._load_terms()

    def _delete_selected(self) -> None:
        term = self._selected_term()
        if term is None:
            QMessageBox.information(self, "Глоссарий", "Выберите термин для удаления.")
            return
        ans = QMessageBox.question(
            self,
            "Удаление термина",
            f"Удалить термин «{term.source_term} → {term.target_term}»?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            self.db.delete_glossary_term(term.id, self.user)
            self._load_terms()

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт глоссария в CSV", "glossary.csv", "CSV файл (*.csv)"
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["source_term", "target_term", "source_lang", "target_lang", "category", "comment"])
            for t in self._terms:
                writer.writerow([t.source_term, t.target_term, t.source_lang, t.target_lang, t.category, t.comment])
        QMessageBox.information(self, "Экспорт CSV", f"Экспортировано терминов: {len(self._terms)}")

    def _import_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Импорт глоссария из CSV", "", "CSV файл (*.csv);;Все файлы (*.*)"
        )
        if not path:
            return
        added = 0
        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f, delimiter=";")
                for row in reader:
                    src = (row.get("source_term") or "").strip()
                    tgt = (row.get("target_term") or "").strip()
                    if src and tgt:
                        self.db.add_glossary_term(
                            source_term=src,
                            target_term=tgt,
                            source_lang=(row.get("source_lang") or "Английский").strip(),
                            target_lang=(row.get("target_lang") or "Русский").strip(),
                            category=(row.get("category") or "Импорт").strip(),
                            comment=(row.get("comment") or "").strip(),
                            actor=self.user,
                        )
                        added += 1
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка импорта", f"Не удалось прочитать CSV:\n{exc}")
            return
        self._load_terms()
        QMessageBox.information(self, "Импорт CSV", f"Добавлено терминов: {added}")
