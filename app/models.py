from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class User:
    id: int
    username: str
    full_name: str
    email: str
    role_code: str
    role_name: str
    is_active: bool
    created_at: str
    last_login: str = ""

    @property
    def is_admin(self) -> bool:
        return self.role_code == "admin"

    @property
    def can_edit_glossary(self) -> bool:
        return self.role_code in ("admin", "linguist")


@dataclass
class TranslationRecord:
    id: int
    user_id: int
    username: str
    source_lang: str
    target_lang: str
    original_text: str
    translated_text: str
    ocr_engine: str
    translator_engine: str
    ocr_time_ms: float
    translate_time_ms: float
    ocr_confidence: float
    source_type: str       # "screen" | "file"
    is_favorite: bool
    is_verified: bool
    notes: str
    created_at: str


@dataclass
class GlossaryTerm:
    id: int
    source_term: str
    target_term: str
    source_lang: str
    target_lang: str
    category: str
    comment: str
    created_by: int
    author_name: str
    updated_at: str


@dataclass
class AuditEntry:
    id: int
    user_id: int
    username: str
    action: str
    details: str
    created_at: str


@dataclass
class Language:
    """Справочная запись поддерживаемого языка (таблица languages)."""
    id: int
    code: str
    name: str
    tesseract_code: str
    is_active: bool


@dataclass
class GlossaryCategory:
    """Категория терминов глоссария (таблица glossary_categories)."""
    id: int
    name: str
    description: str
    created_at: str


@dataclass
class TranslationTag:
    """Пользовательский или системный тег перевода (таблица translation_tags)."""
    id: int
    name: str
    color_hex: str
    description: str


@dataclass
class UserSettings:
    """Персональные настройки пользователя (таблица user_settings)."""
    id: int
    user_id: int
    theme: str
    font_size: int
    capture_hotkey: str
    close_hotkey: str
    ocr_preprocess: bool
    ocr_upscale: bool
    ocr_contrast: float
    ocr_auto_invert: bool
    apply_glossary: bool
    updated_at: str


@dataclass
class UserStatistics:
    total_translations: int = 0
    favorite_translations: int = 0
    verified_translations: int = 0
    screen_translations: int = 0
    file_translations: int = 0
    avg_ocr_ms: float = 0.0
    avg_translate_ms: float = 0.0
    total_chars_translated: int = 0
    language_pairs: Dict[str, int] = field(default_factory=dict)


@dataclass
class SystemStatistics:
    total_users: int = 0
    active_users: int = 0
    total_translations: int = 0
    total_glossary_terms: int = 0
    total_audit_events: int = 0
    users_by_role: Dict[str, int] = field(default_factory=dict)
    recent_activity_dates: List[str] = field(default_factory=list)
