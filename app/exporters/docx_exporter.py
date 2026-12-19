from datetime import datetime
from typing import List, Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from app.models import GlossaryTerm, TranslationRecord, User, UserStatistics


def _set_document_base_font(doc: Document, font_name: str = "Calibri", size_pt: int = 11) -> None:
    normal_style = doc.styles["Normal"]
    normal_style.font.name = font_name
    normal_style.font.size = Pt(size_pt)


def _add_styled_heading(doc: Document, title: str, subtitle: str = "") -> None:
    heading = doc.add_heading(title, level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if subtitle:
        p = doc.add_paragraph(subtitle)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(100, 116, 139)


def export_translations_to_docx(
    output_path: str,
    records: List[TranslationRecord],
    user: User,
    stats: Optional[UserStatistics] = None,
    report_title: str = "Отчёт по истории экранного перевода",
) -> None:
    """Формирует структурированный документ Word (.docx) с историей переводов и сводной статистикой."""
    doc = Document()
    _set_document_base_font(doc)

    generated_at = datetime.now().strftime("%d.%m.%Y %H:%M")
    _add_styled_heading(
        doc,
        report_title,
        f"Пользователь: {user.full_name} ({user.username}, роль: {user.role_name}) | Сформировано: {generated_at}",
    )

    # Блок сводной статистики
    if stats is not None:
        doc.add_heading("Сводная статистика", level=2)
        summary_table = doc.add_table(rows=1, cols=2)
        summary_table.style = "Table Grid"
        hdr = summary_table.rows[0].cells
        hdr[0].text = "Показатель"
        hdr[1].text = "Значение"

        metrics = [
            ("Всего записей в отчёте", str(len(records))),
            ("Всего переводов пользователя", str(stats.total_translations)),
            ("Избранных переводов", str(stats.favorite_translations)),
            ("Переводов с экрана / из файлов", f"{stats.screen_translations} / {stats.file_translations}"),
            ("Среднее время OCR (Tesseract 5 LSTM)", f"{stats.avg_ocr_ms:.1f} мс"),
            ("Среднее время перевода (Google NMT)", f"{stats.avg_translate_ms:.1f} мс"),
            ("Всего переведено символов", str(stats.total_chars_translated)),
        ]
        for label, val in metrics:
            row_cells = summary_table.add_row().cells
            row_cells[0].text = label
            row_cells[1].text = val
        doc.add_paragraph("")

    # Таблица переводов
    doc.add_heading(f"Журнал переводов ({len(records)})", level=2)
    if not records:
        doc.add_paragraph("Записи по заданным параметрам отсутствуют.")
    else:
        table = doc.add_table(rows=1, cols=6)
        table.style = "Table Grid"
        headers = ["Дата", "Направление", "Оригинал (OCR)", "Перевод", "Источник", "Время (мс)"]
        for idx, h_text in enumerate(headers):
            cell = table.rows[0].cells[idx]
            cell.text = h_text
            for p in cell.paragraphs:
                for run in p.runs:
                    run.bold = True

        for rec in records:
            cells = table.add_row().cells
            cells[0].text = rec.created_at
            cells[1].text = f"{rec.source_lang} → {rec.target_lang}"
            cells[2].text = rec.original_text
            cells[3].text = rec.translated_text
            src_label = "Экран" if rec.source_type == "screen" else "Файл"
            if rec.is_favorite:
                src_label += " ★"
            cells[4].text = src_label
            cells[5].text = f"OCR: {int(rec.ocr_time_ms)}\nMT: {int(rec.translate_time_ms)}"

    doc.save(output_path)


def export_glossary_to_docx(
    output_path: str,
    terms: List[GlossaryTerm],
    user: User,
) -> None:
    """Формирует документ Word (.docx) с терминологическим глоссарием системы."""
    doc = Document()
    _set_document_base_font(doc)

    generated_at = datetime.now().strftime("%d.%m.%Y %H:%M")
    _add_styled_heading(
        doc,
        "Терминологический глоссарий экранного переводчика",
        f"Экспортировал: {user.full_name} ({user.role_name}) | Дата: {generated_at} | Терминов: {len(terms)}",
    )

    if not terms:
        doc.add_paragraph("Глоссарий пуст.")
    else:
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"
        headers = ["Исходный термин", "Перевод", "Языки", "Категория", "Комментарий"]
        for idx, h_text in enumerate(headers):
            cell = table.rows[0].cells[idx]
            cell.text = h_text
            for p in cell.paragraphs:
                for run in p.runs:
                    run.bold = True

        for term in terms:
            cells = table.add_row().cells
            cells[0].text = term.source_term
            cells[1].text = term.target_term
            cells[2].text = f"{term.source_lang} → {term.target_lang}"
            cells[3].text = term.category
            cells[4].text = term.comment

    doc.save(output_path)
