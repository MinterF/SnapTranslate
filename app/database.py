import os
import shutil
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from app.constants import (
    DB_PATH,
    DEFAULT_ACCOUNTS,
    DEFAULT_GLOSSARY_CATEGORIES,
    DEFAULT_GLOSSARY_TERMS,
    DEFAULT_TRANSLATION_TAGS,
    LANGUAGES,
    ROLE_ADMIN,
    ROLE_DESCRIPTIONS,
    ROLE_LABELS,
    ROLE_LINGUIST,
    ROLE_USER,
)
from app.models import (
    AuditEntry,
    GlossaryCategory,
    GlossaryTerm,
    Language,
    SystemStatistics,
    TranslationRecord,
    TranslationTag,
    User,
    UserSettings,
    UserStatistics,
)
from app.security import hash_password, verify_password


class DatabaseManager:
    """
    Реляционная СУБД приложения на базе SQLite (10 нормализованных таблиц,
    внешние ключи, индексы, параметризованные SQL-запросы).

    Таблицы схемы:
    1. roles                 - справочник ролей доступа;
    2. users                 - учётные записи пользователей;
    3. translations          - история экранных и файловых переводов;
    4. glossary              - терминологический глоссарий;
    5. audit_log             - журнал аудита событий безопасности и операций;
    6. languages             - справочник поддерживаемых языков (ISO + Tesseract);
    7. glossary_categories   - справочник категорий терминов глоссария;
    8. translation_tags      - справочник тегов для классификации переводов;
    9. translation_tag_links - таблица связи M:N между переводами и тегами;
    10. user_settings        - персональные настройки интерфейса и OCR пользователей.
    """

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self._init_schema()
        self._seed_defaults()

    # Инициализация схемы и начальных данных
    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            -- 1. Справочник ролей разграничения доступа
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                description TEXT DEFAULT ''
            );

            -- 2. Учётные записи пользователей системы
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT DEFAULT '',
                role_id INTEGER NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP DEFAULT '',
                FOREIGN KEY (role_id) REFERENCES roles(id)
            );

            -- 3. История распознаваний и переводов с телеметрией
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                source_lang TEXT NOT NULL,
                target_lang TEXT NOT NULL,
                original_text TEXT NOT NULL,
                translated_text TEXT NOT NULL,
                ocr_engine TEXT DEFAULT 'Tesseract 5 (LSTM)',
                translator_engine TEXT DEFAULT 'Google Translate',
                ocr_time_ms REAL DEFAULT 0.0,
                translate_time_ms REAL DEFAULT 0.0,
                ocr_confidence REAL DEFAULT 0.0,
                source_type TEXT DEFAULT 'screen',
                is_favorite INTEGER NOT NULL DEFAULT 0,
                is_verified INTEGER NOT NULL DEFAULT 0,
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- 4. Терминологический глоссарий для постобработки переводов
            CREATE TABLE IF NOT EXISTS glossary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_term TEXT NOT NULL,
                target_term TEXT NOT NULL,
                source_lang TEXT NOT NULL,
                target_lang TEXT NOT NULL,
                category TEXT DEFAULT 'Общее',
                comment TEXT DEFAULT '',
                created_by INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            );

            -- 5. Журнал аудита событий безопасности и операций пользователей
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            );

            -- 6. Справочник поддерживаемых языков (ISO-код для NMT и код модели Tesseract)
            CREATE TABLE IF NOT EXISTS languages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                tesseract_code TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );

            -- 7. Справочник категорий терминологического глоссария
            CREATE TABLE IF NOT EXISTS glossary_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            -- 8. Справочник тегов для классификации и фильтрации переводов
            CREATE TABLE IF NOT EXISTS translation_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                color_hex TEXT NOT NULL DEFAULT '#3B82F6',
                description TEXT DEFAULT ''
            );

            -- 9. Связующая таблица M:N между записями переводов и тегами
            CREATE TABLE IF NOT EXISTS translation_tag_links (
                translation_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY (translation_id, tag_id),
                FOREIGN KEY (translation_id) REFERENCES translations(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES translation_tags(id) ON DELETE CASCADE
            );

            -- 10. Персональные настройки интерфейса, горячих клавиш и OCR для каждого пользователя
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                theme TEXT NOT NULL DEFAULT 'dark',
                font_size INTEGER NOT NULL DEFAULT 14,
                capture_hotkey TEXT NOT NULL DEFAULT 'f1',
                close_hotkey TEXT NOT NULL DEFAULT 'esc',
                ocr_preprocess INTEGER NOT NULL DEFAULT 1,
                ocr_upscale INTEGER NOT NULL DEFAULT 1,
                ocr_contrast REAL NOT NULL DEFAULT 1.25,
                ocr_auto_invert INTEGER NOT NULL DEFAULT 1,
                apply_glossary INTEGER NOT NULL DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- Индексы для ускорения выборок истории, глоссария, аудита, связей тегов и настроек
            CREATE INDEX IF NOT EXISTS idx_translations_user ON translations(user_id, id DESC);
            CREATE INDEX IF NOT EXISTS idx_glossary_pair ON glossary(source_lang, target_lang);
            CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(id DESC);
            CREATE INDEX IF NOT EXISTS idx_tag_links_tag ON translation_tag_links(tag_id);
            CREATE INDEX IF NOT EXISTS idx_user_settings_user ON user_settings(user_id);
            """
        )
        self.conn.commit()

    def _seed_defaults(self) -> None:
        cur = self.conn.cursor()

        # Идемпотентное заполнение справочника ролей
        for code in (ROLE_ADMIN, ROLE_LINGUIST, ROLE_USER):
            cur.execute(
                "INSERT OR IGNORE INTO roles (code, name, description) VALUES (?, ?, ?)",
                (code, ROLE_LABELS[code], ROLE_DESCRIPTIONS[code]),
            )

        # Идемпотентное заполнение справочника поддерживаемых языков из constants.LANGUAGES
        for spec in LANGUAGES.values():
            cur.execute(
                """
                INSERT OR IGNORE INTO languages (code, name, tesseract_code, is_active)
                VALUES (?, ?, ?, 1)
                """,
                (spec.iso_code, spec.display_name, spec.tesseract_code),
            )

        # Идемпотентное заполнение справочника категорий глоссария
        for cat_name, cat_desc in DEFAULT_GLOSSARY_CATEGORIES:
            cur.execute(
                "INSERT OR IGNORE INTO glossary_categories (name, description) VALUES (?, ?)",
                (cat_name, cat_desc),
            )

        # Идемпотентное заполнение справочника тегов переводов
        for tag_name, color_hex, tag_desc in DEFAULT_TRANSLATION_TAGS:
            cur.execute(
                """
                INSERT OR IGNORE INTO translation_tags (name, color_hex, description)
                VALUES (?, ?, ?)
                """,
                (tag_name, color_hex, tag_desc),
            )

        # Первичное создание базовых учётных записей и начального глоссария (только для пустой БД)
        existing_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_users == 0:
            for username, raw_pwd, full_name, role_code, email in DEFAULT_ACCOUNTS:
                role_id = self._get_role_id(role_code)
                cur.execute(
                    """
                    INSERT INTO users (username, password_hash, full_name, email, role_id, is_active)
                    VALUES (?, ?, ?, ?, ?, 1)
                    """,
                    (username, hash_password(raw_pwd), full_name, email, role_id),
                )
            self.conn.commit()

            linguist_row = cur.execute("SELECT id FROM users WHERE username = 'linguist'").fetchone()
            author_id = linguist_row["id"] if linguist_row else None
            for src_t, tgt_t, src_l, tgt_l, cat, comment in DEFAULT_GLOSSARY_TERMS:
                cur.execute(
                    """
                    INSERT INTO glossary (source_term, target_term, source_lang, target_lang, category, comment, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (src_t, tgt_t, src_l, tgt_l, cat, comment, author_id),
                )
            cur.execute(
                "INSERT INTO audit_log (user_id, username, action, details) VALUES (NULL, 'system', 'INIT_DB', 'Инициализация БД (10 таблиц) и создание базовых учётных записей')",
            )

        # Идемпотентное создание персональных настроек по умолчанию для всех существующих пользователей
        user_rows = cur.execute("SELECT id FROM users").fetchall()
        for u_row in user_rows:
            cur.execute(
                "INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)",
                (int(u_row["id"]),),
            )

        self.conn.commit()

    def _get_role_id(self, role_code: str) -> int:
        row = self.conn.execute("SELECT id FROM roles WHERE code = ?", (role_code,)).fetchone()
        if not row:
            raise ValueError(f"Неизвестная роль: {role_code}")
        return int(row["id"])

    # Пользователи и авторизация
    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=int(row["id"]),
            username=row["username"],
            full_name=row["full_name"],
            email=row["email"] or "",
            role_code=row["role_code"],
            role_name=row["role_name"],
            is_active=bool(row["is_active"]),
            created_at=str(row["created_at"] or ""),
            last_login=str(row["last_login"] or ""),
        )

    def authenticate(self, username: str, password: str) -> Tuple[Optional[User], str]:
        row = self.conn.execute(
            """
            SELECT u.*, r.code AS role_code, r.name AS role_name
            FROM users u
            JOIN roles r ON r.id = u.role_id
            WHERE lower(u.username) = lower(?)
            """,
            (username.strip(),),
        ).fetchone()
        if not row:
            return None, "Пользователь с таким логином не найден."
        if not row["is_active"]:
            return None, "Учётная запись заблокирована администратором."
        if not verify_password(password, row["password_hash"]):
            self.log_action(int(row["id"]), row["username"], "LOGIN_FAILED", "Неверный пароль")
            return None, "Неверный пароль."

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, row["id"]))
        self.conn.commit()

        user = self._row_to_user(row)
        user.last_login = now_str
        self.log_action(user.id, user.username, "LOGIN_SUCCESS", f"Вход в систему ({user.role_name})")
        return user, ""

    def create_user(
        self,
        username: str,
        password: str,
        full_name: str,
        role_code: str = ROLE_USER,
        email: str = "",
        actor: Optional[User] = None,
    ) -> Tuple[Optional[User], str]:
        clean_login = username.strip()
        exists = self.conn.execute(
            "SELECT id FROM users WHERE lower(username) = lower(?)", (clean_login,)
        ).fetchone()
        if exists:
            return None, "Пользователь с таким логином уже существует."

        role_id = self._get_role_id(role_code)
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO users (username, password_hash, full_name, email, role_id, is_active)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (clean_login, hash_password(password), full_name.strip(), email.strip(), role_id),
        )
        new_id = int(cur.lastrowid)
        # Автоматически инициализируем строку персональных настроек для нового пользователя
        cur.execute("INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)", (new_id,))
        self.conn.commit()

        actor_id = actor.id if actor else new_id
        actor_name = actor.username if actor else clean_login
        self.log_action(
            actor_id,
            actor_name,
            "USER_CREATED",
            f"Создан пользователь '{clean_login}' с ролью '{role_code}'",
        )
        return self.get_user_by_id(new_id), ""

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        row = self.conn.execute(
            """
            SELECT u.*, r.code AS role_code, r.name AS role_name
            FROM users u
            JOIN roles r ON r.id = u.role_id
            WHERE u.id = ?
            """,
            (user_id,),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def get_all_users(self, search: str = "") -> List[User]:
        if search.strip():
            like = f"%{search.strip()}%"
            rows = self.conn.execute(
                """
                SELECT u.*, r.code AS role_code, r.name AS role_name
                FROM users u
                JOIN roles r ON r.id = u.role_id
                WHERE u.username LIKE ? OR u.full_name LIKE ? OR u.email LIKE ?
                ORDER BY u.id ASC
                """,
                (like, like, like),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT u.*, r.code AS role_code, r.name AS role_name
                FROM users u
                JOIN roles r ON r.id = u.role_id
                ORDER BY u.id ASC
                """
            ).fetchall()
        return [self._row_to_user(r) for r in rows]

    def update_user_profile(self, user_id: int, full_name: str, email: str) -> Optional[User]:
        self.conn.execute(
            "UPDATE users SET full_name = ?, email = ? WHERE id = ?",
            (full_name.strip(), email.strip(), user_id),
        )
        self.conn.commit()
        user = self.get_user_by_id(user_id)
        if user:
            self.log_action(user.id, user.username, "PROFILE_UPDATED", "Обновлены данные личного кабинета")
        return user

    def change_password(self, user_id: int, old_password: str, new_password: str) -> Tuple[bool, str]:
        row = self.conn.execute("SELECT username, password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return False, "Пользователь не найден."
        if not verify_password(old_password, row["password_hash"]):
            return False, "Текущий пароль указан неверно."
        self.conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), user_id),
        )
        self.conn.commit()
        self.log_action(user_id, row["username"], "PASSWORD_CHANGED", "Пользователь сменил пароль")
        return True, ""

    def admin_update_user(
        self,
        user_id: int,
        full_name: str,
        email: str,
        role_code: str,
        is_active: bool,
        new_password: str = "",
        actor: Optional[User] = None,
    ) -> Tuple[bool, str]:
        target = self.get_user_by_id(user_id)
        if not target:
            return False, "Пользователь не найден."
        if actor and target.id == actor.id and (not is_active or role_code != ROLE_ADMIN):
            return False, "Нельзя заблокировать или лишить прав администратора текущую учётную запись."

        role_id = self._get_role_id(role_code)
        if new_password.strip():
            self.conn.execute(
                """
                UPDATE users
                SET full_name = ?, email = ?, role_id = ?, is_active = ?, password_hash = ?
                WHERE id = ?
                """,
                (full_name.strip(), email.strip(), role_id, int(is_active), hash_password(new_password), user_id),
            )
        else:
            self.conn.execute(
                """
                UPDATE users
                SET full_name = ?, email = ?, role_id = ?, is_active = ?
                WHERE id = ?
                """,
                (full_name.strip(), email.strip(), role_id, int(is_active), user_id),
            )
        self.conn.commit()
        if actor:
            self.log_action(
                actor.id,
                actor.username,
                "ADMIN_USER_EDIT",
                f"Изменён пользователь '{target.username}' (роль={role_code}, активен={is_active})",
            )
        return True, ""

    def admin_delete_user(self, user_id: int, actor: User) -> Tuple[bool, str]:
        if user_id == actor.id:
            return False, "Нельзя удалить собственную учётную запись."
        target = self.get_user_by_id(user_id)
        if not target:
            return False, "Пользователь не найден."
        self.conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        self.conn.commit()
        self.log_action(actor.id, actor.username, "ADMIN_USER_DELETE", f"Удалён пользователь '{target.username}'")
        return True, ""

    # История переводов
    @staticmethod
    def _row_to_translation(row: sqlite3.Row) -> TranslationRecord:
        return TranslationRecord(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            username=row["username"],
            source_lang=row["source_lang"],
            target_lang=row["target_lang"],
            original_text=row["original_text"],
            translated_text=row["translated_text"],
            ocr_engine=row["ocr_engine"] or "",
            translator_engine=row["translator_engine"] or "",
            ocr_time_ms=float(row["ocr_time_ms"] or 0.0),
            translate_time_ms=float(row["translate_time_ms"] or 0.0),
            ocr_confidence=float(row["ocr_confidence"] or 0.0),
            source_type=row["source_type"] or "screen",
            is_favorite=bool(row["is_favorite"]),
            is_verified=bool(row["is_verified"]),
            notes=row["notes"] or "",
            created_at=str(row["created_at"] or ""),
        )

    def add_translation(
        self,
        user_id: int,
        src: str,
        tgt: str,
        orig: str,
        trans: str,
        ocr_engine: str,
        translator_engine: str,
        ocr_time_ms: float = 0.0,
        translate_time_ms: float = 0.0,
        ocr_confidence: float = 0.0,
        source_type: str = "screen",
    ) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO translations (
                user_id, source_lang, target_lang, original_text, translated_text,
                ocr_engine, translator_engine, ocr_time_ms, translate_time_ms,
                ocr_confidence, source_type
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                src,
                tgt,
                orig,
                trans,
                ocr_engine,
                translator_engine,
                round(ocr_time_ms, 1),
                round(translate_time_ms, 1),
                round(ocr_confidence, 3),
                source_type,
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def get_translations(
        self,
        user_id: Optional[int] = None,
        search_query: str = "",
        only_favorites: bool = False,
        source_type: str = "",
        date_from: str = "",
        date_to: str = "",
        limit: int = 200,
    ) -> List[TranslationRecord]:
        clauses = []
        params: List[object] = []

        if user_id is not None:
            clauses.append("t.user_id = ?")
            params.append(user_id)
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            clauses.append("(t.original_text LIKE ? OR t.translated_text LIKE ? OR t.notes LIKE ?)")
            params.extend([like, like, like])
        if only_favorites:
            clauses.append("t.is_favorite = 1")
        if source_type in ("screen", "file"):
            clauses.append("t.source_type = ?")
            params.append(source_type)
        if date_from.strip():
            clauses.append("date(t.created_at) >= date(?)")
            params.append(date_from.strip())
        if date_to.strip():
            clauses.append("date(t.created_at) <= date(?)")
            params.append(date_to.strip())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT t.*, u.username
            FROM translations t
            JOIN users u ON u.id = t.user_id
            {where_sql}
            ORDER BY t.id DESC
            LIMIT ?
        """
        params.append(limit)
        rows = self.conn.execute(sql, tuple(params)).fetchall()
        return [self._row_to_translation(r) for r in rows]

    def update_translation(
        self,
        record_id: int,
        translated_text: str,
        is_favorite: bool,
        is_verified: bool,
        notes: str,
        actor: Optional[User] = None,
    ) -> None:
        self.conn.execute(
            """
            UPDATE translations
            SET translated_text = ?, is_favorite = ?, is_verified = ?, notes = ?
            WHERE id = ?
            """,
            (translated_text.strip(), int(is_favorite), int(is_verified), notes.strip(), record_id),
        )
        self.conn.commit()
        if actor:
            self.log_action(actor.id, actor.username, "TRANSLATION_EDITED", f"Отредактирована запись #{record_id}")

    def toggle_favorite(self, record_id: int) -> bool:
        row = self.conn.execute("SELECT is_favorite FROM translations WHERE id = ?", (record_id,)).fetchone()
        if not row:
            return False
        new_val = 0 if row["is_favorite"] else 1
        self.conn.execute("UPDATE translations SET is_favorite = ? WHERE id = ?", (new_val, record_id))
        self.conn.commit()
        return bool(new_val)

    def delete_translation(self, record_id: int, actor: Optional[User] = None) -> None:
        self.conn.execute("DELETE FROM translations WHERE id = ?", (record_id,))
        self.conn.commit()
        if actor:
            self.log_action(actor.id, actor.username, "TRANSLATION_DELETED", f"Удалена запись #{record_id}")

    def clear_user_history(self, user: User) -> int:
        cur = self.conn.execute("DELETE FROM translations WHERE user_id = ?", (user.id,))
        self.conn.commit()
        self.log_action(user.id, user.username, "HISTORY_CLEARED", f"Удалено записей: {cur.rowcount}")
        return cur.rowcount

    # Терминологический глоссарий
    @staticmethod
    def _row_to_glossary(row: sqlite3.Row) -> GlossaryTerm:
        return GlossaryTerm(
            id=int(row["id"]),
            source_term=row["source_term"],
            target_term=row["target_term"],
            source_lang=row["source_lang"],
            target_lang=row["target_lang"],
            category=row["category"] or "Общее",
            comment=row["comment"] or "",
            created_by=int(row["created_by"] or 0),
            author_name=row["author_name"] or "system",
            updated_at=str(row["updated_at"] or ""),
        )

    def get_glossary_terms(
        self,
        search_query: str = "",
        source_lang: str = "",
        target_lang: str = "",
    ) -> List[GlossaryTerm]:
        clauses = []
        params: List[object] = []
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            clauses.append("(g.source_term LIKE ? OR g.target_term LIKE ? OR g.category LIKE ?)")
            params.extend([like, like, like])
        if source_lang and source_lang != "Все" and source_lang != "Автоопределение":
            clauses.append("g.source_lang = ?")
            params.append(source_lang)
        if target_lang and target_lang != "Все":
            clauses.append("g.target_lang = ?")
            params.append(target_lang)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT g.*, COALESCE(u.username, 'system') AS author_name
            FROM glossary g
            LEFT JOIN users u ON u.id = g.created_by
            {where_sql}
            ORDER BY g.category ASC, g.source_term ASC
        """
        rows = self.conn.execute(sql, tuple(params)).fetchall()
        return [self._row_to_glossary(r) for r in rows]

    def add_glossary_term(
        self,
        source_term: str,
        target_term: str,
        source_lang: str,
        target_lang: str,
        category: str,
        comment: str,
        actor: User,
    ) -> int:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO glossary (source_term, target_term, source_lang, target_lang, category, comment, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_term.strip(),
                target_term.strip(),
                source_lang,
                target_lang,
                category.strip() or "Общее",
                comment.strip(),
                actor.id,
            ),
        )
        self.conn.commit()
        self.log_action(
            actor.id,
            actor.username,
            "GLOSSARY_ADD",
            f"Добавлен термин '{source_term.strip()}' -> '{target_term.strip()}'",
        )
        return int(cur.lastrowid)

    def update_glossary_term(
        self,
        term_id: int,
        source_term: str,
        target_term: str,
        source_lang: str,
        target_lang: str,
        category: str,
        comment: str,
        actor: User,
    ) -> None:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.conn.execute(
            """
            UPDATE glossary
            SET source_term = ?, target_term = ?, source_lang = ?, target_lang = ?,
                category = ?, comment = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                source_term.strip(),
                target_term.strip(),
                source_lang,
                target_lang,
                category.strip() or "Общее",
                comment.strip(),
                now_str,
                term_id,
            ),
        )
        self.conn.commit()
        self.log_action(actor.id, actor.username, "GLOSSARY_EDIT", f"Обновлён термин #{term_id}: '{source_term.strip()}'")

    def delete_glossary_term(self, term_id: int, actor: User) -> None:
        self.conn.execute("DELETE FROM glossary WHERE id = ?", (term_id,))
        self.conn.commit()
        self.log_action(actor.id, actor.username, "GLOSSARY_DELETE", f"Удалён термин #{term_id}")

    # Справочники языков, категорий глоссария и тегов
    def get_languages(self, only_active: bool = False) -> List[Language]:
        """Возвращает список поддерживаемых языков из таблицы languages."""
        if only_active:
            rows = self.conn.execute(
                "SELECT id, code, name, tesseract_code, is_active FROM languages WHERE is_active = 1 ORDER BY id ASC"
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT id, code, name, tesseract_code, is_active FROM languages ORDER BY id ASC"
            ).fetchall()
        return [
            Language(
                id=int(r["id"]),
                code=r["code"],
                name=r["name"],
                tesseract_code=r["tesseract_code"],
                is_active=bool(r["is_active"]),
            )
            for r in rows
        ]

    def get_glossary_categories(self) -> List[GlossaryCategory]:
        """Возвращает список категорий терминологического глоссария."""
        rows = self.conn.execute(
            "SELECT id, name, description, created_at FROM glossary_categories ORDER BY id ASC"
        ).fetchall()
        return [
            GlossaryCategory(
                id=int(r["id"]),
                name=r["name"],
                description=r["description"] or "",
                created_at=str(r["created_at"] or ""),
            )
            for r in rows
        ]

    def get_translation_tags(self) -> List[TranslationTag]:
        """Возвращает полный справочник тегов для классификации переводов."""
        rows = self.conn.execute(
            "SELECT id, name, color_hex, description FROM translation_tags ORDER BY id ASC"
        ).fetchall()
        return [
            TranslationTag(
                id=int(r["id"]),
                name=r["name"],
                color_hex=r["color_hex"] or "#3B82F6",
                description=r["description"] or "",
            )
            for r in rows
        ]

    def add_tag_to_translation(self, translation_id: int, tag_id: int) -> None:
        """Привязывает тег к записи перевода в таблице связи M:N (translation_tag_links)."""
        self.conn.execute(
            "INSERT OR IGNORE INTO translation_tag_links (translation_id, tag_id) VALUES (?, ?)",
            (translation_id, tag_id),
        )
        self.conn.commit()

    def remove_tag_from_translation(self, translation_id: int, tag_id: int) -> None:
        """Удаляет связь между записью перевода и тегом из таблицы translation_tag_links."""
        self.conn.execute(
            "DELETE FROM translation_tag_links WHERE translation_id = ? AND tag_id = ?",
            (translation_id, tag_id),
        )
        self.conn.commit()

    def get_tags_for_translation(self, translation_id: int) -> List[TranslationTag]:
        """Возвращает все теги, назначенные указанной записи перевода."""
        rows = self.conn.execute(
            """
            SELECT tt.id, tt.name, tt.color_hex, tt.description
            FROM translation_tags tt
            JOIN translation_tag_links ttl ON ttl.tag_id = tt.id
            WHERE ttl.translation_id = ?
            ORDER BY tt.id ASC
            """,
            (translation_id,),
        ).fetchall()
        return [
            TranslationTag(
                id=int(r["id"]),
                name=r["name"],
                color_hex=r["color_hex"] or "#3B82F6",
                description=r["description"] or "",
            )
            for r in rows
        ]

    # Персональные настройки пользователей (user_settings)
    @staticmethod
    def _row_to_user_settings(row: sqlite3.Row) -> UserSettings:
        return UserSettings(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            theme=row["theme"],
            font_size=int(row["font_size"]),
            capture_hotkey=row["capture_hotkey"],
            close_hotkey=row["close_hotkey"],
            ocr_preprocess=bool(row["ocr_preprocess"]),
            ocr_upscale=bool(row["ocr_upscale"]),
            ocr_contrast=float(row["ocr_contrast"]),
            ocr_auto_invert=bool(row["ocr_auto_invert"]),
            apply_glossary=bool(row["apply_glossary"]),
            updated_at=str(row["updated_at"] or ""),
        )

    def get_user_settings(self, user_id: int) -> UserSettings:
        """
        Возвращает персональные настройки пользователя.
        Если запись ещё не создана, автоматически добавляет её со значениями по умолчанию
        (при несуществующем user_id срабатывает ограничение внешнего ключа).
        """
        row = self.conn.execute(
            "SELECT * FROM user_settings WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            self.conn.execute(
                "INSERT OR IGNORE INTO user_settings (user_id) VALUES (?)",
                (user_id,),
            )
            self.conn.commit()
            row = self.conn.execute(
                "SELECT * FROM user_settings WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if not row:
            raise ValueError(f"Настройки для пользователя #{user_id} не найдены.")
        return self._row_to_user_settings(row)

    def save_user_settings(
        self,
        user_id: int,
        theme: str = "dark",
        font_size: int = 14,
        capture_hotkey: str = "f1",
        close_hotkey: str = "esc",
        ocr_preprocess: bool = True,
        ocr_upscale: bool = True,
        ocr_contrast: float = 1.25,
        ocr_auto_invert: bool = True,
        apply_glossary: bool = True,
    ) -> UserSettings:
        """Создаёт или обновляет персональные настройки пользователя (UPSERT по user_id)."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.conn.execute(
            """
            INSERT INTO user_settings (
                user_id, theme, font_size, capture_hotkey, close_hotkey,
                ocr_preprocess, ocr_upscale, ocr_contrast, ocr_auto_invert,
                apply_glossary, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                theme = excluded.theme,
                font_size = excluded.font_size,
                capture_hotkey = excluded.capture_hotkey,
                close_hotkey = excluded.close_hotkey,
                ocr_preprocess = excluded.ocr_preprocess,
                ocr_upscale = excluded.ocr_upscale,
                ocr_contrast = excluded.ocr_contrast,
                ocr_auto_invert = excluded.ocr_auto_invert,
                apply_glossary = excluded.apply_glossary,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                theme.strip() or "dark",
                int(font_size),
                capture_hotkey.strip().lower() or "f1",
                close_hotkey.strip().lower() or "esc",
                int(bool(ocr_preprocess)),
                int(bool(ocr_upscale)),
                round(float(ocr_contrast), 2),
                int(bool(ocr_auto_invert)),
                int(bool(apply_glossary)),
                now_str,
            ),
        )
        self.conn.commit()
        return self.get_user_settings(user_id)

    # Статистика и журнал аудита
    def get_user_statistics(self, user_id: int) -> UserStatistics:
        stats = UserStatistics()
        row = self.conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN is_favorite = 1 THEN 1 ELSE 0 END) AS favs,
                SUM(CASE WHEN is_verified = 1 THEN 1 ELSE 0 END) AS verified,
                SUM(CASE WHEN source_type = 'screen' THEN 1 ELSE 0 END) AS scr,
                SUM(CASE WHEN source_type = 'file' THEN 1 ELSE 0 END) AS fls,
                AVG(ocr_time_ms) AS avg_ocr,
                AVG(translate_time_ms) AS avg_tr,
                SUM(LENGTH(original_text)) AS total_chars
            FROM translations
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
        if row and row["total"]:
            stats.total_translations = int(row["total"])
            stats.favorite_translations = int(row["favs"] or 0)
            stats.verified_translations = int(row["verified"] or 0)
            stats.screen_translations = int(row["scr"] or 0)
            stats.file_translations = int(row["fls"] or 0)
            stats.avg_ocr_ms = float(row["avg_ocr"] or 0.0)
            stats.avg_translate_ms = float(row["avg_tr"] or 0.0)
            stats.total_chars_translated = int(row["total_chars"] or 0)

        pair_rows = self.conn.execute(
            """
            SELECT source_lang || ' → ' || target_lang AS pair, COUNT(*) AS cnt
            FROM translations
            WHERE user_id = ?
            GROUP BY pair
            ORDER BY cnt DESC
            """,
            (user_id,),
        ).fetchall()
        stats.language_pairs = {r["pair"]: int(r["cnt"]) for r in pair_rows}
        return stats

    def get_system_statistics(self) -> SystemStatistics:
        stats = SystemStatistics()
        stats.total_users = int(self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
        stats.active_users = int(self.conn.execute("SELECT COUNT(*) FROM users WHERE is_active = 1").fetchone()[0])
        stats.total_translations = int(self.conn.execute("SELECT COUNT(*) FROM translations").fetchone()[0])
        stats.total_glossary_terms = int(self.conn.execute("SELECT COUNT(*) FROM glossary").fetchone()[0])
        stats.total_audit_events = int(self.conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0])

        role_rows = self.conn.execute(
            """
            SELECT r.name, COUNT(u.id) AS cnt
            FROM roles r
            LEFT JOIN users u ON u.role_id = r.id
            GROUP BY r.id
            """
        ).fetchall()
        stats.users_by_role = {r["name"]: int(r["cnt"]) for r in role_rows}
        return stats

    def log_action(self, user_id: Optional[int], username: str, action: str, details: str = "") -> None:
        self.conn.execute(
            "INSERT INTO audit_log (user_id, username, action, details) VALUES (?, ?, ?, ?)",
            (user_id, username, action, details),
        )
        self.conn.commit()

    def get_audit_log(self, filter_text: str = "", limit: int = 200) -> List[AuditEntry]:
        if filter_text.strip():
            like = f"%{filter_text.strip()}%"
            rows = self.conn.execute(
                """
                SELECT id, COALESCE(user_id, 0) AS user_id, username, action, details, created_at
                FROM audit_log
                WHERE username LIKE ? OR action LIKE ? OR details LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (like, like, like, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT id, COALESCE(user_id, 0) AS user_id, username, action, details, created_at
                FROM audit_log
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            AuditEntry(
                id=int(r["id"]),
                user_id=int(r["user_id"]),
                username=r["username"],
                action=r["action"],
                details=r["details"] or "",
                created_at=str(r["created_at"] or ""),
            )
            for r in rows
        ]

    # Резервное копирование и восстановление БД
    def backup_database(self, destination_path: str, actor: User) -> None:
        self.conn.commit()
        dst_conn = sqlite3.connect(destination_path)
        try:
            self.conn.backup(dst_conn)
        finally:
            dst_conn.close()
        self.log_action(actor.id, actor.username, "DB_BACKUP", f"Резервная копия сохранена в {destination_path}")

    def restore_database(self, source_path: str, actor: User) -> None:
        if not os.path.exists(source_path):
            raise FileNotFoundError(f"Файл резервной копии не найден: {source_path}")
        # Проверяем целостность выбранного SQLite-файла перед заменой
        check_conn = sqlite3.connect(source_path)
        try:
            tables = {
                r[0]
                for r in check_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            required = {"roles", "users", "translations", "glossary", "audit_log"}
            if not required.issubset(tables):
                raise ValueError("Выбранный файл не является корректной резервной копией БД системы.")
        finally:
            check_conn.close()

        self.conn.close()
        shutil.copy2(source_path, self.db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        # Домиграция схемы и справочников на случай восстановления из более старой резервной копии (5 таблиц)
        self._init_schema()
        self._seed_defaults()
        self.log_action(actor.id, actor.username, "DB_RESTORE", f"База восстановлена из {source_path}")

    def close(self) -> None:
        if self.conn:
            self.conn.close()
            self.conn = None
