"""Turn the report HTML into a right-to-left Word document (pandoc, then python-docx fixes).

pandoc keeps the text, headings, lists, tables, links and images; this module then makes every
Arabic paragraph right-to-left, sets fonts, table borders and direction, page breaks before
each chapter, A4 margins and page numbers.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Arial"
ARABIC = re.compile(r"[؀-ۿ]")
NAVY = RGBColor(0x1F, 0x5C, 0x99)
BRASS = RGBColor(0x7A, 0x5C, 0x2E)


def run_pandoc(html: Path, out: Path, resources: Path) -> None:
    subprocess.run(["pandoc", str(html), "-f", "html", "-t", "docx", "-o", str(out),
                    f"--resource-path={resources}"], check=True)


def _set(el: OxmlElement, tag: str, **attrs: str) -> OxmlElement:
    child = el.find(qn(tag))
    if child is None:
        child = OxmlElement(tag)
        el.append(child)
    for k, v in attrs.items():
        child.set(qn(f"w:{k}"), v)
    return child


def style_run(run: docx.text.run.Run, size: float | None = None) -> None:
    rpr = run._r.get_or_add_rPr()
    _set(rpr, "w:rFonts", ascii=FONT, hAnsi=FONT, cs=FONT, eastAsia=FONT)
    if ARABIC.search(run.text or ""):
        _set(rpr, "w:rtl")
    if size:
        run.font.size = Pt(size)
        _set(rpr, "w:szCs", val=str(int(size * 2)))


def style_paragraph(p: docx.text.paragraph.Paragraph, in_table: bool = False) -> None:
    arabic = bool(ARABIC.search(p.text))
    code = p.style.name.startswith("Source Code") or p.style.name == "Verbatim"
    if arabic and not code:
        _set(p._p.get_or_add_pPr(), "w:bidi")
        if p.alignment is None:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    elif not in_table:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    size = 9 if in_table else (9 if code else None)
    for run in p.runs:
        style_run(run, size)


def find_style(d: docx.document.Document, name: str):
    """A style by name, ignoring case (pandoc names headings 'heading 1'); None if missing."""
    return next((st for st in d.styles if st.name and st.name.lower() == name.lower()), None)


def style_headings(d: docx.document.Document) -> None:
    for name, size, colour in (("Heading 1", 18, NAVY), ("Heading 2", 14, BRASS), ("Heading 3", 12, None)):
        st = find_style(d, name)
        if st is None:
            continue
        st.font.size, st.font.bold = Pt(size), True
        st.font.color.rgb = colour or RGBColor(0x11, 0x12, 0x14)
        rpr = st.element.get_or_add_rPr()
        _set(rpr, "w:rFonts", ascii=FONT, hAnsi=FONT, cs=FONT)
        _set(rpr, "w:szCs", val=str(size * 2))
        _set(rpr, "w:bCs")
    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        st = find_style(d, name)
        if st is not None:
            st.font.size = Pt(11)
            rpr = st.element.get_or_add_rPr()
            _set(rpr, "w:rFonts", ascii=FONT, hAnsi=FONT, cs=FONT)
            _set(rpr, "w:szCs", val="22")


def style_table(t: docx.table.Table) -> None:
    tblpr = t._tbl.tblPr
    _set(tblpr, "w:bidiVisual")
    _set(tblpr, "w:tblW", w="5000", type="pct")
    borders = _set(tblpr, "w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        _set(borders, f"w:{side}", val="single", sz="4", space="0", color="BFB6A3")
    for i, row in enumerate(t.rows):
        for cell in row.cells:
            if i == 0:
                _set(cell._tc.get_or_add_tcPr(), "w:shd", val="clear", color="auto", fill="F5F1E9")
            for p in cell.paragraphs:
                style_paragraph(p, in_table=True)


def set_widths(t: docx.table.Table, widths_cm: list[float]) -> None:
    """Fixed column widths (pandoc's automatic widths squeeze the long first column)."""
    _set(t._tbl.tblPr, "w:tblLayout", type="fixed")
    grid = t._tbl.tblGrid
    for col, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
        col.set(qn("w:w"), str(int(w * 567)))
    for row in t.rows:
        for cell, w in zip(row._tr.findall(qn("w:tc")), widths_cm):
            _set(cell.get_or_add_tcPr(), "w:tcW", w=str(int(w * 567)), type="dxa")


def table_widths(t: docx.table.Table) -> None:
    first = t.rows[0].cells[0].text.strip()
    n = len(t.columns)
    if first in ("القواعد", "الحالة") and n > 2:
        stub = 6.5 if first == "القواعد" else 1.6
        set_widths(t, [stub] + [(17 - stub) / (n - 1)] * (n - 1))


COVER_LINES = {"مقرر تحليل وتصميم الأعمال 1": (15, NAVY, False), "دراسة حالة": (12, None, False),
               "«ميزان»: نظام دعم قرار الموافقة على التمويل الشخصي": (20, NAVY, True)}


def style_cover(d: docx.document.Document) -> None:
    """Centre the cover lines and images (everything before the first heading)."""
    for p in d.paragraphs:
        if p.style.name.lower().startswith("heading"):
            break
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        size, colour, bold = COVER_LINES.get(p.text.strip(), (12, None, False))
        for r in p.runs:
            r.font.size, r.font.bold = Pt(size), bold or None
            _set(r._r.get_or_add_rPr(), "w:szCs", val=str(size * 2))
            if colour:
                r.font.color.rgb = colour


def drop_title(d: docx.document.Document) -> None:
    for p in list(d.paragraphs):
        if p.style.name.lower() == "title":
            p._p.getparent().remove(p._p)


def chapter_breaks(d: docx.document.Document) -> None:
    """A page break before every Heading 1 except the first one after the cover."""
    for p in d.paragraphs:
        if p.style.name.lower() == "heading 1":
            _set(p._p.get_or_add_pPr(), "w:pageBreakBefore")


def page_setup(d: docx.document.Document) -> None:
    for s in d.sections:
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin = s.bottom_margin = Cm(2)
        _set(s._sectPr, "w:bidi")
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for kind, text in (("begin", None), (None, " PAGE "), ("end", None)):
            run = p.add_run()
            if kind:
                fld = OxmlElement("w:fldChar")
                fld.set(qn("w:fldCharType"), kind)
                run._r.append(fld)
            else:
                instr = OxmlElement("w:instrText")
                instr.set(qn("xml:space"), "preserve")
                instr.text = text
                run._r.append(instr)


def fit_images(d: docx.document.Document, max_width_cm: float = 17.0) -> None:
    for shape in d.inline_shapes:
        if shape.width > Cm(max_width_cm):
            ratio = Cm(max_width_cm) / shape.width
            shape.width, shape.height = Cm(max_width_cm), int(shape.height * ratio)


def fix_docx(path: Path) -> None:
    d = docx.Document(str(path))
    drop_title(d)
    style_headings(d)
    for p in d.paragraphs:
        style_paragraph(p)
    for t in d.tables:
        style_table(t)
        table_widths(t)
    style_cover(d)
    chapter_breaks(d)
    page_setup(d)
    fit_images(d)
    d.save(str(path))


def build_docx(html: Path, out: Path, resources: Path) -> Path:
    run_pandoc(html, out, resources)
    fix_docx(out)
    return out
