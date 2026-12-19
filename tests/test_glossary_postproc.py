import unittest

from app.models import GlossaryTerm
from app.translators.glossary_postproc import apply_glossary_terms


def _make_term(src: str, tgt: str) -> GlossaryTerm:
    return GlossaryTerm(
        id=1,
        source_term=src,
        target_term=tgt,
        source_lang="Английский",
        target_lang="Русский",
        category="ИИ",
        comment="",
        created_by=2,
        author_name="linguist",
        updated_at="",
    )


class TestGlossaryPostproc(unittest.TestCase):
    def test_empty_glossary_or_text_returns_unchanged(self) -> None:
        text, applied = apply_glossary_terms("hello", "привет", [])
        self.assertEqual(text, "привет")
        self.assertEqual(applied, [])

        text2, applied2 = apply_glossary_terms("   ", "пусто", [_make_term("a", "б")])
        self.assertEqual(text2, "пусто")
        self.assertEqual(applied2, [])

    def test_exact_match_case_insensitive(self) -> None:
        terms = [_make_term("neural network", "нейронная сеть")]
        text, applied = apply_glossary_terms("Neural Network", "Нейронная сеть (машинное)", terms)
        self.assertEqual(text, "нейронная сеть")
        self.assertEqual(applied, ["neural network → нейронная сеть"])

    def test_longest_phrase_has_priority(self) -> None:
        terms = [
            _make_term("network", "сеть"),
            _make_term("neural network", "нейронная сеть"),
        ]
        text, applied = apply_glossary_terms(
            "Using neural network for OCR",
            "Используем neural network для распознавания",
            terms,
        )
        self.assertEqual(text, "Используем нейронная сеть для распознавания")
        self.assertEqual(len(applied), 1)
        self.assertIn("neural network", applied[0])

    def test_word_boundary_prevents_partial_replacement(self) -> None:
        terms = [_make_term("cat", "кот")]
        text, applied = apply_glossary_terms("catalog entry", "запись catalog", terms)
        self.assertEqual(text, "запись catalog")
        self.assertEqual(applied, [])


if __name__ == "__main__":
    unittest.main()
