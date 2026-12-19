import os
import sys
from dataclasses import dataclass
from typing import Dict, List


def get_base_path() -> str:
    """Возвращает корневую директорию приложения (работает и в PyInstaller .exe)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BASE_PATH = get_base_path()
CONFIG_PATH = os.path.join(BASE_PATH, "config.json")
DB_PATH = os.path.join(BASE_PATH, "translator_vkr.db")
TESSERACT_CMD = os.path.join(BASE_PATH, "Tesseract-OCR", "tesseract.exe")
ICON_PATH = os.path.join(BASE_PATH, "icon.ico")

ROLE_ADMIN = "admin"
ROLE_LINGUIST = "linguist"
ROLE_USER = "user"

ROLE_LABELS: Dict[str, str] = {
    ROLE_ADMIN: "Администратор",
    ROLE_LINGUIST: "Лингвист-редактор",
    ROLE_USER: "Пользователь",
}

ROLE_DESCRIPTIONS: Dict[str, str] = {
    ROLE_ADMIN: "Полный доступ: управление пользователями и ролями, просмотр аудита, резервное копирование БД, управление глоссарием и переводом.",
    ROLE_LINGUIST: "Редактирование и пополнение терминологического глоссария, проверка переводов, экспорт отчётов и работа с переводчиком.",
    ROLE_USER: "Экранный перевод и перевод файлов изображений, ведение личной истории и избранного, личный кабинет и экспорт личных отчётов.",
}

DEFAULT_ACCOUNTS = (
    ("admin", "Admin123!", "Системный администратор", ROLE_ADMIN, "admin@translator.local"),
    ("linguist", "Linguist123!", "Лингвист-редактор", ROLE_LINGUIST, "linguist@translator.local"),
    ("user", "User123!", "Базовый пользователь", ROLE_USER, "user@translator.local"),
)

DEFAULT_GLOSSARY_TERMS = (
    ("neural network", "нейронная сеть", "Английский", "Русский", "ИИ и ML", "Базовый термин"),
    ("machine translation", "машинный перевод", "Английский", "Русский", "ИИ и ML", "Направление NLP"),
    ("optical character recognition", "оптическое распознавание символов", "Английский", "Русский", "OCR", "Расшифровка OCR"),
    ("screen translator", "экранный переводчик", "Английский", "Русский", "ПО", "Название класса ПО"),
    ("deep learning", "глубокое обучение", "Английский", "Русский", "ИИ и ML", "Подраздел машинного обучения"),
    ("overlay", "оверлей", "Английский", "Русский", "Интерфейс", "Поверхностное окно вывода"),
)

# Справочник категорий терминологического глоссария (для таблицы glossary_categories)
DEFAULT_GLOSSARY_CATEGORIES = (
    ("Общее", "Общеупотребительные термины и базовые понятия"),
    ("ИИ и ML", "Терминология искусственного интеллекта, машинного и глубокого обучения"),
    ("OCR", "Термины оптического распознавания символов и предобработки изображений"),
    ("Интерфейс", "Элементы графического интерфейса пользователя и экранных оверлеев"),
    ("ПО", "Общие понятия разработки, архитектуры и эксплуатации программного обеспечения"),
    ("БД и SQL", "Термины реляционных баз данных, SQL-запросов и ссылочной целостности"),
)

# Справочник тегов для классификации записей переводов (для таблицы translation_tags)
DEFAULT_TRANSLATION_TAGS = (
    ("Учебное", "#3B82F6", "Учебные материалы, статьи и конспекты"),
    ("Техдокументация", "#10B981", "Техническая документация, спецификации и руководства"),
    ("Важно", "#EF4444", "Приоритетные переводы для повторного использования"),
    ("Проверить", "#F59E0B", "Переводы, требующие дополнительной вычитки лингвистом"),
)


@dataclass(frozen=True)
class LanguageSpec:
    display_name: str
    iso_code: str          # Google Translate (en, ru, ja, zh-CN, ...)
    tesseract_code: str    # Tesseract traineddata (eng, rus, jpn, chi_sim)


AUTO_LANG_NAME = "Автоопределение"

LANGUAGES: Dict[str, LanguageSpec] = {
    "Английский": LanguageSpec("Английский", "en", "eng"),
    "Русский": LanguageSpec("Русский", "ru", "rus"),
    "Японский": LanguageSpec("Японский", "ja", "jpn"),
    "Китайский": LanguageSpec("Китайский", "zh-CN", "chi_sim"),
    "Немецкий": LanguageSpec("Немецкий", "de", "eng"),
    "Французский": LanguageSpec("Французский", "fr", "eng"),
    "Испанский": LanguageSpec("Испанский", "es", "eng"),
}

SOURCE_LANGUAGE_NAMES: List[str] = [AUTO_LANG_NAME] + list(LANGUAGES.keys())
TARGET_LANGUAGE_NAMES: List[str] = list(LANGUAGES.keys())

OCR_ENGINE_LABEL = "Tesseract 5 (LSTM)"
TRANSLATOR_BACKEND_LABEL = "Google Translate (NMT API)"
