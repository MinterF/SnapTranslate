import os
import sqlite3
import tempfile
import unittest

from app.database import DatabaseManager


class TestDatabaseManager(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    def test_schema_has_10_tables_5_indexes_and_fk_integrity(self) -> None:
        cur = self.db.conn.cursor()
        tables = {
            r[0]
            for r in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        indexes = {
            r[0]
            for r in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"
            )
        }
        fk_enabled = cur.execute("PRAGMA foreign_keys").fetchone()[0]
        fk_issues = cur.execute("PRAGMA foreign_key_check").fetchall()

        self.assertEqual(len(tables), 10)
        self.assertEqual(len(indexes), 5)
        self.assertEqual(fk_enabled, 1)
        self.assertEqual(fk_issues, [])

    def test_authenticate_default_roles(self) -> None:
        admin, msg = self.db.authenticate("admin", "Admin123!")
        self.assertIsNotNone(admin, msg)
        self.assertEqual(admin.role_code, "admin")

        bad, _ = self.db.authenticate("admin", "WrongPassword")
        self.assertIsNone(bad)

    def test_translation_tags_and_cascade_delete(self) -> None:
        user, _ = self.db.authenticate("user", "User123!")
        rec_id = self.db.add_translation(
            user_id=user.id,
            src="Английский",
            tgt="Русский",
            orig="Neural network",
            trans="Нейронная сеть",
            ocr_engine="Tesseract 5 (LSTM)",
            translator_engine="Google Translate",
            ocr_time_ms=110.0,
            translate_time_ms=220.0,
            ocr_confidence=0.95,
        )
        tags = self.db.get_translation_tags()
        self.assertGreaterEqual(len(tags), 2)

        self.db.add_tag_to_translation(rec_id, tags[0].id)
        linked = self.db.get_tags_for_translation(rec_id)
        self.assertEqual([t.id for t in linked], [tags[0].id])

        self.db.delete_translation(rec_id, user)
        self.assertEqual(self.db.get_tags_for_translation(rec_id), [])

    def test_user_settings_and_glossary_crud(self) -> None:
        linguist, _ = self.db.authenticate("linguist", "Linguist123!")
        settings = self.db.save_user_settings(
            user_id=linguist.id,
            theme="light",
            font_size=16,
            capture_hotkey="ctrl+q",
            ocr_contrast=1.5,
        )
        self.assertEqual(settings.theme, "light")
        self.assertEqual(settings.font_size, 16)

        term_id = self.db.add_glossary_term(
            source_term="tokenization",
            target_term="токенизация",
            source_lang="Английский",
            target_lang="Русский",
            category="ИИ и ML",
            comment="Тестовый термин",
            actor=linguist,
        )
        terms = self.db.get_glossary_terms(search_query="tokenization")
        self.assertEqual(len(terms), 1)
        self.assertEqual(terms[0].id, term_id)

        self.db.delete_glossary_term(term_id, linguist)
        self.assertEqual(self.db.get_glossary_terms(search_query="tokenization"), [])

    def test_backup_and_restore_database(self) -> None:
        admin, _ = self.db.authenticate("admin", "Admin123!")
        backup_path = os.path.join(self.tmp.name, "backup.db")
        self.db.backup_database(backup_path, admin)
        self.assertTrue(os.path.exists(backup_path))

        conn = sqlite3.connect(backup_path)
        cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        conn.close()
        self.assertEqual(cnt, 3)

        self.db.restore_database(backup_path, admin)
        self.assertEqual(len(self.db.get_all_users()), 3)


if __name__ == "__main__":
    unittest.main()
