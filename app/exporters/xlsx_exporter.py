from datetime import datetime
from typing import List, Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.models import GlossaryTerm, TranslationRecord, User, UserStatistics

HEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10)
TITLE_FONT = Font(name="Calibri", size=13, bold=True, color="0F172A")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def _style_header_row(ws, row_idx: int, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 24


def _autofit_columns(ws, max_width: int = 52) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = str(cell.value or "")
            longest_line = max((len(line) for line in val.splitlines()), default=0)
            if longest_line > max_len:
                max_len = longest_line
        ws.column_dimensions[col_letter].width = max(12, min(max_len + 4, max_width))


def export_translations_to_xlsx(
    output_path: str,
    records: List[TranslationRecord],
    user: User,
    stats: Optional[UserStatistics] = None,
    glossary_terms: Optional[List[GlossaryTerm]] = None,
) -> None:
    """Формирует многолистовую книгу Excel (.xlsx): Переводы, Статистика и (опционально) Глоссарий."""
    wb = Workbook()

    # Лист 1: История переводов
    ws = wb.active
    ws.title = "Переводы"
    ws["A1"] = "Отчёт по истории экранного перевода"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = (
        f"Пользователь: {user.full_name} ({user.username}, {user.role_name}) | "
        f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    )
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    headers = [
        "ID",
        "Дата и время",
        "Пользователь",
        "Исходный язык",
        "Целевой язык",
        "Исходный текст (OCR)",
        "Перевод",
        "Источник",
        "OCR (мс)",
        "Перевод (мс)",
        "Уверенность OCR",
        "Избранное",
        "Проверено",
        "Примечание",
    ]
    header_row = 4
    for col_idx, title in enumerate(headers, start=1):
        ws.cell(row=header_row, column=col_idx, value=title)
    _style_header_row(ws, header_row, len(headers))

    for row_offset, rec in enumerate(records, start=header_row + 1):
        values = [
            rec.id,
            rec.created_at,
            rec.username,
            rec.source_lang,
            rec.target_lang,
            rec.original_text,
            rec.translated_text,
            "Экран" if rec.source_type == "screen" else "Файл",
            round(rec.ocr_time_ms, 1),
            round(rec.translate_time_ms, 1),
            round(rec.ocr_confidence * 100.0, 1),
            "Да" if rec.is_favorite else "Нет",
            "Да" if rec.is_verified else "Нет",
            rec.notes,
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_offset, column=col_idx, value=val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=(col_idx in (6, 7, 14)))

    last_row = max(header_row, header_row + len(records))
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(headers))}{last_row}"
    ws.freeze_panes = f"A{header_row + 1}"
    _autofit_columns(ws)

    # Лист 2: Сводная статистика
    if stats is not None:
        ws_stats = wb.create_sheet("Статистика")
        ws_stats["A1"] = "Сводная статистика пользователя"
        ws_stats["A1"].font = TITLE_FONT

        ws_stats.cell(row=3, column=1, value="Показатель")
        ws_stats.cell(row=3, column=2, value="Значение")
        _style_header_row(ws_stats, 3, 2)

        metric_rows = [
            ("Всего записей в выгрузке", len(records)),
            ("Всего переводов пользователя", stats.total_translations),
            ("Избранных переводов", stats.favorite_translations),
            ("Проверенных переводов", stats.verified_translations),
            ("Переводов с экрана", stats.screen_translations),
            ("Переводов из файлов изображений", stats.file_translations),
            ("Среднее время OCR (мс)", round(stats.avg_ocr_ms, 1)),
            ("Среднее время перевода (мс)", round(stats.avg_translate_ms, 1)),
            ("Суммарно переведено символов", stats.total_chars_translated),
        ]
        for idx, (label, val) in enumerate(metric_rows, start=4):
            c1 = ws_stats.cell(row=idx, column=1, value=label)
            c2 = ws_stats.cell(row=idx, column=2, value=val)
            c1.font = BODY_FONT
            c2.font = BODY_FONT
            c1.border = THIN_BORDER
            c2.border = THIN_BORDER

        if stats.language_pairs:
            start_pair_row = 4 + len(metric_rows) + 2
            ws_stats.cell(row=start_pair_row, column=1, value="Языковая пара")
            ws_stats.cell(row=start_pair_row, column=2, value="Количество")
            _style_header_row(ws_stats, start_pair_row, 2)
            for idx, (pair, cnt) in enumerate(stats.language_pairs.items(), start=start_pair_row + 1):
                c1 = ws_stats.cell(row=idx, column=1, value=pair)
                c2 = ws_stats.cell(row=idx, column=2, value=cnt)
                c1.font = BODY_FONT
                c2.font = BODY_FONT
                c1.border = THIN_BORDER
                c2.border = THIN_BORDER
        _autofit_columns(ws_stats)

    # Лист 3: Глоссарий (если передан)
    if glossary_terms is not None:
        ws_gl = wb.create_sheet("Глоссарий")
        _populate_glossary_sheet(ws_gl, glossary_terms)

    wb.save(output_path)


def _populate_glossary_sheet(ws, terms: List[GlossaryTerm]) -> None:
    ws["A1"] = "Терминологический глоссарий"
    ws["A1"].font = TITLE_FONT
    headers = ["ID", "Исходный термин", "Перевод", "Исходный язык", "Целевой язык", "Категория", "Комментарий", "Автор"]
    for idx, title in enumerate(headers, start=1):
        ws.cell(row=3, column=idx, value=title)
    _style_header_row(ws, 3, len(headers))

    for row_idx, term in enumerate(terms, start=4):
        vals = [
            term.id,
            term.source_term,
            term.target_term,
            term.source_lang,
            term.target_lang,
            term.category,
            term.comment,
            term.author_name,
        ]
        for col_idx, val in enumerate(vals, start=1):
            c = ws.cell(row=row_idx, column=col_idx, value=val)
            c.font = BODY_FONT
            c.border = THIN_BORDER
            c.alignment = Alignment(vertical="top", wrap_text=(col_idx in (2, 3, 7)))

    last_row = max(3, 3 + len(terms))
    ws.auto_filter.ref = f"A3:{get_column_letter(len(headers))}{last_row}"
    ws.freeze_panes = "A4"
    _autofit_columns(ws)


def export_glossary_to_xlsx(output_path: str, terms: List[GlossaryTerm]) -> None:
    """Экспортирует терминологический глоссарий в отдельный файл Excel (.xlsx)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Глоссарий"
    _populate_glossary_sheet(ws, terms)
    wb.save(output_path)
