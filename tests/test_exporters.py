import os
import tempfile
import unittest

from docx import Document
from openpyxl import load_workbook

from app.exporters.docx_exporter import export_glossary_to_docx, export_translations_to_docx
from app.exporters.xlsx_exporter import export_glossary_to_xlsx, export_translations_to_xlsx
from app.models import GlossaryTerm, TranslationRecord, User, UserStatistics


class TestExporters(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.user = User(
            id=1,
            username="admin",
            full_name="Системный администратор",
            email="admin@translator.local",
            role_code="admin",
            role_name="Администратор",
            is_active=True,
            created_at="2026-11-20 12:00:00",
            last_login="2026-12-19 15:00:00",
        )
        self.records = [
            TranslationRecord(
                id=1,
                user_id=1,
                username="admin",
                source_lang="Английский",
                target_lang="Русский",
                original_text="Hello world",
                translated_text="Привет мир",
                ocr_engine="Tesseract 5 (LSTM)",
                translator_engine="Google Translate",
                ocr_time_ms=110.0,
                translate_time_ms=220.0,
                ocr_confidence=0.95,
                source_type="screen",
                is_favorite=True,
                is_verified=True,
                notes="Проверено",
                created_at="2026-12-19 15:10:00",
            )
        ]
        self.stats = UserStatistics(
            total_translations=1,
            favorite_translations=1,
            verified_translations=1,
            screen_translations=1,
            file_translations=0,
            avg_ocr_ms=110.0,
            avg_translate_ms=220.0,
            total_chars_translated=10,
            language_pairs={"Английский → Русский": 1},
        )
        self.terms = [
            GlossaryTerm(
                id=1,
                source_term="overlay",
                target_term="оверлей",
                source_lang="Английский",
                target_lang="Русский",
                category="Интерфейс",
                comment="Окно вывода",
                created_by=2,
                author_name="linguist",
                updated_at="2026-12-19 15:00:00",
            )
        ]

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_export_translations_and_glossary_docx(self) -> None:
        tr_path = os.path.join(self.tmp.name, "report.docx")
        export_translations_to_docx(tr_path, self.records, self.user, self.stats)
        doc = Document(tr_path)
        self.assertEqual(len(doc.tables), 2)

        gl_path = os.path.join(self.tmp.name, "glossary.docx")
        export_glossary_to_docx(gl_path, self.terms, self.user)
        gl_doc = Document(gl_path)
        self.assertEqual(len(gl_doc.tables), 1)

    def test_export_translations_and_glossary_xlsx(self) -> None:
        tr_path = os.path.join(self.tmp.name, "report.xlsx")
        export_translations_to_xlsx(tr_path, self.records, self.user, self.stats, self.terms)
        wb = load_workbook(tr_path)
        self.assertEqual(wb.sheetnames, ["Переводы", "Статистика", "Глоссарий"])

        gl_path = os.path.join(self.tmp.name, "glossary.xlsx")
        export_glossary_to_xlsx(gl_path, self.terms)
        gl_wb = load_workbook(gl_path)
        self.assertGreaterEqual(len(gl_wb.sheetnames), 1)


if __name__ == "__main__":
    unittest.main()
