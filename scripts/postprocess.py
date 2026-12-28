#!/usr/bin/env python3
"""Постобработка DOCX после сборки через Pandoc.

Приводит документ к требованиям ДВФУ:
- поля: левое 30 мм, правое 15 мм, верхнее 20 мм, нижнее 25 мм;
- основной текст: Times New Roman 14 pt, полуторный интервал,
  отступ первой строки 1.25 см, выравнивание по ширине, чёрный цвет;
- заголовки: Times New Roman, полужирный, чёрный цвет,
  выравнивание по центру, без отступа первой строки;
- каждый заголовок первого уровня начинается с новой страницы;
- заголовок оглавления: «Содержание»;
- стили TOC 1..9: правый таб-стоп с отточием для номера страницы;
- нумерованные списки: отступ слева 1.25 см, висячий 0.6 см;
- таблицы: Times New Roman 12 pt, одинарный интервал.

Использование:
    python3 postprocess.py <путь к .docx>
"""

import sys
from pathlib import Path

from docx import Document
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run

FONT = "Times New Roman"
BODY_SIZE = 14
HEADING_H1_SIZE = 16
HEADING_SIZE = 14
TABLE_SIZE = 12

THEME_FONT_ATTRS = (
    qn("w:asciiTheme"),
    qn("w:hAnsiTheme"),
    qn("w:eastAsiaTheme"),
    qn("w:cstheme"),
)
THEME_COLOR_ATTRS = (
    qn("w:themeColor"),
    qn("w:themeShade"),
    qn("w:themeTint"),
)
FONT_ATTRS = ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia")

HEADING_STYLE_NAMES = (
    "Heading",
    "Heading 1",
    "Heading 2",
    "Heading 3",
    "Heading 4",
    "Heading 5",
    "Heading 6",
    "Title",
    "Subtitle",
    "TOC Heading",
)

TOC_TITLES = {"Table of Contents", "Contents", "Оглавление", "Содержание"}


def _get_style(doc, name):
    try:
        return doc.styles[name]
    except KeyError:
        return None


def iter_paragraphs(doc):
    """Все абзацы в теле документа, включая w:sdt и таблицы."""
    for p in doc.element.body.iter(qn("w:p")):
        yield Paragraph(p, doc._body)


def _iter_runs(par):
    """Все run'ы абзаца, включая run'ы внутри w:hyperlink."""
    for r in par._p.iter(qn("w:r")):
        yield Run(r, par)


def _clean_rpr_fonts(rpr, name=FONT):
    """Убирает шрифты и принудительно задаёт Times New Roman."""
    if rpr is None:
        return

    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        return

    for attr in THEME_FONT_ATTRS:
        rfonts.attrib.pop(attr, None)

    for attr in FONT_ATTRS:
        rfonts.set(qn(attr), name)


def _clean_rpr_color(rpr):
    """Убирает цвета. Цвет делается явно чёрным."""
    if rpr is None:
        return

    color = rpr.find(qn("w:color"))
    if color is None:
        return

    for attr in THEME_COLOR_ATTRS:
        color.attrib.pop(attr, None)

    color.set(qn("w:val"), "000000")


def _set_style_font(style, size=BODY_SIZE, bold=None, black=True):
    style.font.name = FONT
    style.font.size = Pt(size)

    if bold is not None:
        style.font.bold = bold
    if black:
        style.font.color.rgb = RGBColor(0, 0, 0)

    rpr = style.element.find(qn("w:rPr"))
    _clean_rpr_fonts(rpr)

    if black:
        _clean_rpr_color(rpr)


def _set_run_font(run, size=None, bold=None, black=True):
    run.font.name = FONT
    
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if black:
        run.font.color.rgb = RGBColor(0, 0, 0)

    rpr = run._r.get_or_add_rPr()
    _clean_rpr_fonts(rpr)

    if black:
        _clean_rpr_color(rpr)


def apply_page_margins(doc):
    for section in doc.sections:
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(1.5)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.5)


def apply_doc_defaults(doc):
    """Чистит docDefaults, чтобы Aptos из темы не наследовался нигде."""
    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))

    if doc_defaults is None:
        return

    rpr_default = doc_defaults.find(qn("w:rPrDefault"))
    if rpr_default is None:
        return

    rpr = rpr_default.find(qn("w:rPr"))
    if rpr is None:
        return

    _clean_rpr_fonts(rpr)
    _clean_rpr_color(rpr)


def get_text_width(doc):
    """Ширина текстовой области: page_width - left - right."""
    section = doc.sections[0]
    if (
        section.page_width is not None
        and section.left_margin is not None
        and section.right_margin is not None
    ):
        return section.page_width - section.left_margin - section.right_margin

    return Cm(16.5)


def apply_body_style(style):
    _set_style_font(style, size=BODY_SIZE, black=True)
    pf = style.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(1.25)
    pf.left_indent = Cm(0)
    pf.right_indent = Cm(0)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)


def apply_heading_style(style, size):
    _set_style_font(style, size=size, bold=True, black=True)
    pf = style.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.first_line_indent = Cm(0)
    pf.left_indent = Cm(0)
    pf.right_indent = Cm(0)
    pf.line_spacing = 1.5
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.keep_with_next = True


def apply_list_style(style):
    _set_style_font(style, size=BODY_SIZE, black=True)
    pf = style.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.left_indent = Cm(1.25)
    pf.first_line_indent = Cm(-0.6)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)


def apply_toc_style(style, level, text_width):
    """Стиль пункта оглавления: отступ по уровню, правый таб с отточием."""
    _set_style_font(style, size=BODY_SIZE, black=True)

    pf = style.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.first_line_indent = Cm(0)
    pf.left_indent = Cm(0.5 * (level - 1))
    pf.right_indent = Cm(0)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.tab_stops.clear_all()
    pf.tab_stops.add_tab_stop(
        text_width,
        WD_TAB_ALIGNMENT.RIGHT,
        WD_TAB_LEADER.DOTS,
    )


def apply_styles(doc):
    text_width = get_text_width(doc)

    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        style = _get_style(doc, name)
        if style is not None:
            apply_body_style(style)

    for name in HEADING_STYLE_NAMES:
        style = _get_style(doc, name)

        if style is None:
            continue
        if name in ("Heading", "Heading 1", "Title", "TOC Heading"):
            size = HEADING_H1_SIZE
        else:
            size = HEADING_SIZE

        apply_heading_style(style, size)

    for name in ("List Number", "List Paragraph", "Numbered List"):
        style = _get_style(doc, name)
        if style is not None:
            apply_list_style(style)

    for i in range(1, 10):
        style = _get_style(doc, f"TOC {i}")
        if style is not None:
            apply_toc_style(style, i, text_width)


def _is_heading_paragraph(par):
    if par.style is None:
        return False

    name = par.style.name or ""
    sid = par.style.style_id or ""

    if name.startswith("Heading") or name in ("Title", "Subtitle", "TOC Heading"):
        return True
    if sid.startswith("Heading") or sid in ("Title", "Subtitle", "TOCHeading"):
        return True

    return False


def _is_heading_1(par):
    if par.style is None:
        return False

    name = par.style.name or ""
    sid = par.style.style_id or ""
    
    return name == "Heading 1" or sid in ("Heading1", "Heading 1")


def _is_toc_paragraph(par):
    if par.style is None:
        return False

    name = (par.style.name or "").upper()
    sid = (par.style.style_id or "").upper()
    
    return name.startswith("TOC") or sid.startswith("TOC")


def fix_toc_heading(doc):
    """Переименовывает 'Table of Contents' в 'Содержание' и оформляет."""
    for par in iter_paragraphs(doc):
        style_name = par.style.name if par.style is not None else ""
        style_id = par.style.style_id if par.style is not None else ""
        text = par.text.strip()

        is_toc_heading = (
            style_name in ("TOC Heading", "TOCHeading")
            or style_id in ("TOCHeading", "TOC Heading")
            or style_name.startswith("TOC Heading")
            or (text in TOC_TITLES and "TOC" in (style_name + style_id))
        )

        if not is_toc_heading:
            continue

        for child in list(par._p):
            if child.tag != qn("w:pPr"):
                par._p.remove(child)

        run = par.add_run("Содержание")
        _set_run_font(run, size=HEADING_H1_SIZE, bold=True, black=True)

        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = par.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.left_indent = Cm(0)
        pf.right_indent = Cm(0)
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(12)


def apply_page_breaks(doc):
    """Каждый заголовок первого уровня начинается с новой страницы."""
    for par in iter_paragraphs(doc):
        if not _is_heading_1(par):
            continue

        par.paragraph_format.page_break_before = True


def apply_direct_formatting(doc):
    for par in iter_paragraphs(doc):
        parent = par._p.getparent()
        if parent is not None and parent.tag == qn("w:tc"):
            continue

        # TOC-абзацы не трогаем: их геометрия задаётся стилями TOC 1..9
        if _is_toc_paragraph(par):
            continue

        ppr = par._p.pPr
        has_num = ppr is not None and ppr.numPr is not None
        style_name = par.style.name if par.style is not None else ""

        if _is_heading_paragraph(par):
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = par.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.left_indent = Cm(0)
            pf.right_indent = Cm(0)
            pf.line_spacing = 1.5

            if style_name in ("Heading 1", "Title", "TOC Heading"):
                size = HEADING_H1_SIZE
            else:
                size = HEADING_SIZE

            for run in _iter_runs(par):
                _set_run_font(run, size=size, bold=True, black=True)

        elif has_num or style_name in ("List Number", "List Paragraph", "Numbered List"):
            pf = par.paragraph_format
            pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf.left_indent = Cm(1.25)
            pf.first_line_indent = Cm(-0.6)
            pf.line_spacing = 1.5

            for run in _iter_runs(par):
                _set_run_font(run, black=True)

        else:
            pf = par.paragraph_format
            pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf.first_line_indent = Cm(1.25)
            pf.left_indent = Cm(0)
            pf.line_spacing = 1.5

            for run in _iter_runs(par):
                _set_run_font(run, black=True)


def apply_tables(doc):
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    pf = par.paragraph_format
                    pf.first_line_indent = Cm(0)
                    pf.left_indent = Cm(0)
                    pf.line_spacing = 1.0
                    pf.space_before = Pt(0)
                    pf.space_after = Pt(0)
                    for run in _iter_runs(par):
                        _set_run_font(run, size=TABLE_SIZE, black=True)


def main():
    if len(sys.argv) < 2:
        print("Использование: postprocess.py <путь к .docx>", file=sys.stderr)
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"Файл не найден: {path}", file=sys.stderr)
        sys.exit(1)

    doc = Document(str(path))

    apply_page_margins(doc)
    apply_doc_defaults(doc)
    apply_styles(doc)
    fix_toc_heading(doc)
    apply_page_breaks(doc)
    apply_direct_formatting(doc)
    apply_tables(doc)

    doc.save(str(path))
    print(f"Постобработка выполнена: {path}")


if __name__ == "__main__":
    main()
