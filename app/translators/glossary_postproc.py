import re
from typing import List, Tuple

from app.models import GlossaryTerm


def apply_glossary_terms(
    original_text: str,
    translated_text: str,
    terms: List[GlossaryTerm],
) -> Tuple[str, List[str]]:
    """
    Проверяет наличие терминов из глоссария в исходном тексте.
    Если исходный термин полностью совпадает с текстом или оставлен непереведённым
    в результате, подставляет утверждённый перевод из глоссария.
    Возвращает (итоговый_текст, список_применённых_терминов).
    """
    if not terms or not original_text.strip():
        return translated_text, []

    applied: List[str] = []
    result = translated_text
    orig_clean = original_text.strip()

    # Сортируем от длинных фраз к коротким, чтобы многословные термины имели приоритет
    sorted_terms = sorted(terms, key=lambda t: len(t.source_term), reverse=True)

    for term in sorted_terms:
        src = term.source_term.strip()
        tgt = term.target_term.strip()
        if not src or not tgt:
            continue

        # 1. Точное совпадение всей фразы с термином глоссария
        if orig_clean.lower() == src.lower():
            applied.append(f"{src} → {tgt}")
            return tgt, applied

        # 2. Термин встречается в оригинале и сохранился без перевода в тексте результата
        pattern = re.compile(rf"(?<!\w){re.escape(src)}(?!\w)", flags=re.IGNORECASE)
        if pattern.search(orig_clean) and pattern.search(result):
            result = pattern.sub(tgt, result)
            applied.append(f"{src} → {tgt}")

    return result, applied
