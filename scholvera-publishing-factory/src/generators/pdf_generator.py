"""
PDF generator for Scholvera Publications workbooks.

Architecture inspired by GATE_EE_2027_Build_Script.py reference implementation.
Key design patterns preserved:
  - Liberation Sans (embedded TTF) instead of unembedded Helvetica
  - DejaVu Sans for checkbox glyph U+2610
  - _SectionMarker flowable for running header accuracy
  - All table rowHeights use None (auto) to prevent text overflow
  - Post-processing strips ghost Helvetica/Symbol font declarations via pypdf
  - Pothi-compatible: 8×11 trim, embedded fonts, B&W interior

Reference: reference_books/gate_ee/GATE_EE_2027_Build_Script.py
"""

from __future__ import annotations
import os
import re
from pathlib import Path
from typing import Any

# Guard: pdf generation is optional — missing reportlab fails gracefully
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, HRFlowable, KeepTogether, Flowable,
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


# ── Font Paths ────────────────────────────────────────────────────────────────

_FONT_PATHS = {
    "ls": [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/Library/Fonts/LiberationSans-Regular.ttf",
        "/usr/local/share/fonts/liberation/LiberationSans-Regular.ttf",
    ],
    "ls_b": [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/Library/Fonts/LiberationSans-Bold.ttf",
    ],
    "ls_i": [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
        "/Library/Fonts/LiberationSans-Italic.ttf",
    ],
    "ls_bi": [
        "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf",
        "/Library/Fonts/LiberationSans-BoldItalic.ttf",
    ],
    "dv": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/DejaVuSans.ttf",
    ],
    "dv_b": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/Library/Fonts/DejaVuSans-Bold.ttf",
    ],
}


def _find_font(key: str) -> str | None:
    for path in _FONT_PATHS.get(key, []):
        if os.path.exists(path):
            return path
    return None


def _register_fonts() -> bool:
    """Register Liberation Sans and DejaVu. Return True if successful."""
    ls = _find_font("ls")
    ls_b = _find_font("ls_b")
    ls_i = _find_font("ls_i")
    ls_bi = _find_font("ls_bi")
    dv = _find_font("dv")
    dv_b = _find_font("dv_b")

    if not (ls and ls_b):
        return False

    try:
        pdfmetrics.registerFont(TTFont("LS", ls))
        pdfmetrics.registerFont(TTFont("LS-B", ls_b))
        if ls_i:
            pdfmetrics.registerFont(TTFont("LS-I", ls_i))
        if ls_bi:
            pdfmetrics.registerFont(TTFont("LS-BI", ls_bi))
        registerFontFamily(
            "LS",
            normal="LS",
            bold="LS-B",
            italic="LS-I" if ls_i else "LS",
            boldItalic="LS-BI" if ls_bi else "LS-B",
        )
        if dv:
            pdfmetrics.registerFont(TTFont("DejaVu", dv))
        if dv_b:
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", dv_b))
        return True
    except Exception:
        return False


# ── Section Marker Flowable ───────────────────────────────────────────────────

class _SectionMarker(Flowable if REPORTLAB_AVAILABLE else object):
    """Zero-height flowable that records which section is on each page.
    Mirrors the pattern in GATE_EE_2027_Build_Script.py.
    """
    def __init__(self, name: str, page_sections: dict):
        if REPORTLAB_AVAILABLE:
            Flowable.__init__(self)
        self.name = name
        self._page_sections = page_sections
        self.width = 0
        self.height = 0

    def draw(self):
        page = self.canv.getPageNumber()
        self._page_sections[page] = self.name

    def wrap(self, aw, ah):
        return 0, 0


# ── Page Constants ────────────────────────────────────────────────────────────

def _page_dimensions(trim_size: str) -> tuple[float, float]:
    if not REPORTLAB_AVAILABLE:
        return 576, 792
    try:
        w, h = (float(x) for x in trim_size.split("x"))
        return w * 72, h * 72
    except (ValueError, AttributeError):
        return 8 * 72, 11 * 72


# ── Main PDF Generator ────────────────────────────────────────────────────────

def generate_pdf(
    manuscript_md: str,
    output_path: str,
    book_title: str,
    book_subtitle: str,
    exam_name: str,
    trim_size: str = "8x11",
    interior: str = "black-white",
) -> str:
    """
    Convert markdown manuscript to print-ready PDF.

    Uses the same font-embedding and post-processing strategy as
    GATE_EE_2027_Build_Script.py to ensure Pothi/KDP print compliance.

    Returns the output path, or raises RuntimeError if reportlab unavailable.
    """
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError(
            "reportlab is not installed. Run: pip install reportlab pypdf"
        )

    fonts_ok = _register_fonts()
    body_font = "LS" if fonts_ok else "Helvetica"
    bold_font = "LS-B" if fonts_ok else "Helvetica-Bold"
    chk_font = "DejaVu" if fonts_ok and _find_font("dv") else body_font

    PW, PH = _page_dimensions(trim_size)
    INNER = 1.0 * inch
    OUTER = 0.75 * inch
    TOP = 0.75 * inch
    BOT = 0.75 * inch
    HDR_H = 0.35 * inch
    FTR_H = 0.30 * inch
    BODY_W = PW - INNER - OUTER

    BLACK = colors.black
    LGRAY = colors.HexColor("#B0B0B0")
    DGRAY = colors.HexColor("#404040")
    MGRAY = colors.HexColor("#686868")
    XGRAY = colors.HexColor("#F2F2F2")
    CHK = "☐"

    page_sections: dict[int, str] = {}

    # ── Header/footer callback (same pattern as reference script) ─────────────
    def _draw_hf(canvas, doc):
        if doc.page <= 2:
            return
        canvas.saveState()
        pn = doc.page
        sec = ""
        for p in range(pn, 0, -1):
            if p in page_sections:
                sec = page_sections[p]
                break
        y_hdr = PH - TOP + 6
        canvas.setFont(body_font, 7.5)
        canvas.setFillColor(DGRAY)
        canvas.drawString(INNER, y_hdr, f"{exam_name}  ·  {book_subtitle}")
        if sec:
            canvas.drawRightString(PW - OUTER, y_hdr, sec)
        canvas.setStrokeColor(LGRAY)
        canvas.setLineWidth(0.5)
        canvas.line(INNER, y_hdr - 4, PW - OUTER, y_hdr - 4)
        y_ftr = BOT - 18
        canvas.setFont(body_font, 8)
        canvas.setFillColor(MGRAY)
        canvas.drawCentredString(PW / 2, y_ftr, f"—  {pn}  —")
        canvas.restoreState()

    # ── Styles ────────────────────────────────────────────────────────────────
    SS = getSampleStyleSheet()
    _FONT_MAP = {
        "Helvetica": body_font, "Helvetica-Bold": bold_font,
        "Helvetica-Oblique": body_font, "Helvetica-BoldOblique": bold_font,
    }
    for _s in SS.byName.values():
        if hasattr(_s, "fontName") and _s.fontName in _FONT_MAP:
            _s.fontName = _FONT_MAP[_s.fontName]

    def sty(name, **kw):
        base = kw.pop("parent", "Normal")
        return ParagraphStyle(name, parent=SS[base], **kw)

    BODY = sty("BODY_PDF", fontSize=9.5, leading=15, spaceAfter=6, fontName=body_font)
    H1 = sty("H1_PDF", parent="Heading1", fontSize=22, leading=28,
             alignment=TA_CENTER, spaceBefore=0, spaceAfter=10, fontName=bold_font)
    H2 = sty("H2_PDF", parent="Heading2", fontSize=14, leading=20,
             alignment=TA_CENTER, spaceBefore=4, spaceAfter=8, fontName=bold_font)
    H3 = sty("H3_PDF", parent="Heading3", fontSize=11, leading=16,
             spaceBefore=10, spaceAfter=4, fontName=bold_font)
    H4 = sty("H4_PDF", parent="Heading4", fontSize=9.5, leading=14,
             spaceBefore=6, spaceAfter=3, fontName=bold_font)
    SMALL = sty("SMALL_PDF", fontSize=8, leading=12, textColor=DGRAY, fontName=body_font)

    def HR(width=None, thick=0.5, color=None, space=4):
        return HRFlowable(
            width=width or BODY_W, thickness=thick,
            color=color or LGRAY, spaceAfter=space, spaceBefore=space,
        )

    def SP(h=6):
        return Spacer(1, h)

    def P(text, style=None):
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return Paragraph(text, style or BODY)

    # ── Convert markdown to story ─────────────────────────────────────────────
    story = []

    def _add_section_marker(name: str):
        story.append(_SectionMarker(name, page_sections))

    lines = manuscript_md.split("\n")
    current_table_lines: list[str] = []
    in_table = False

    def _flush_table():
        nonlocal current_table_lines, in_table
        if not current_table_lines:
            return
        rows = _parse_md_table(current_table_lines)
        if rows:
            n_cols = max(len(r) for r in rows)
            cw = [BODY_W / n_cols] * n_cols
            tbl = Table(rows, colWidths=cw, rowHeights=None)
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), XGRAY),
                ("LINEBELOW", (0, 0), (-1, 0), 0.8, LGRAY),
                ("LINEBELOW", (0, 1), (-1, -1), 0.5, LGRAY),
                ("LINEBEFORE", (0, 0), (-1, -1), 0.5, LGRAY),
                ("LINEAFTER", (-1, 0), (-1, -1), 0.5, LGRAY),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("FONTNAME", (0, 0), (-1, 0), bold_font),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            story.append(tbl)
        current_table_lines = []
        in_table = False

    for line in lines:
        # Page break
        if "---PAGE_BREAK---" in line:
            _flush_table()
            story.append(PageBreak())
            continue

        # Table row
        if line.strip().startswith("|"):
            current_table_lines.append(line)
            in_table = True
            continue
        elif in_table:
            _flush_table()

        # HR
        if line.strip() == "---":
            story.append(HR())
            continue

        # Headings
        if line.startswith("#### "):
            story.append(P(line[5:].strip(), H4))
        elif line.startswith("### "):
            story.append(P(line[4:].strip(), H3))
        elif line.startswith("## "):
            story.append(P(line[3:].strip(), H2))
        elif line.startswith("# "):
            story.append(P(line[2:].strip(), H1))

        # Checkbox bullet
        elif line.strip().startswith("- [ ]") or line.strip().startswith("- [x]"):
            checked = "[x]" in line
            text = re.sub(r"- \[.?\]\s*", "", line).strip()
            sym = "☑" if checked else CHK
            story.append(Paragraph(
                f'<font name="{chk_font}">{sym}</font>  {text}', BODY
            ))

        # Bullet
        elif line.strip().startswith("- "):
            story.append(P("•  " + line.strip()[2:]))

        # Non-empty line → paragraph
        elif line.strip():
            story.append(P(_md_inline(line.strip())))

        # Empty line → small space
        else:
            story.append(SP(3))

    _flush_table()

    # ── Build document ────────────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=(PW, PH),
        leftMargin=INNER,
        rightMargin=OUTER,
        topMargin=TOP + HDR_H,
        bottomMargin=BOT + FTR_H,
        title=book_title,
        author="Scholvera Publications",
    )
    doc.build(story, onFirstPage=_draw_hf, onLaterPages=_draw_hf)

    # ── Post-processing: strip ghost Helvetica/Symbol declarations ────────────
    # Same strategy as reference GATE_EE_2027_Build_Script.py
    _strip_ghost_fonts(output_path)

    return output_path


def _strip_ghost_fonts(pdf_path: str) -> int:
    """Remove unembedded Helvetica/Symbol ghost font declarations via pypdf."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        return 0

    reader = PdfReader(pdf_path)
    writer = PdfWriter()
    writer.clone_reader_document_root(reader)

    removed = 0
    for page in writer.pages:
        res = page.get("/Resources")
        if not res:
            continue
        if hasattr(res, "get_object"):
            res = res.get_object()
        fonts = res.get("/Font")
        if not fonts:
            continue
        if hasattr(fonts, "get_object"):
            fonts = fonts.get_object()
        for key in list(fonts.keys()):
            fobj = fonts[key]
            if hasattr(fobj, "get_object"):
                fobj = fobj.get_object()
            base = str(fobj.get("/BaseFont", ""))
            if "Helvetica" in base or "Symbol" in base:
                del fonts[key]
                removed += 1

    tmp = pdf_path + ".tmp"
    with open(tmp, "wb") as f:
        writer.write(f)
    os.replace(tmp, pdf_path)
    return removed


def _parse_md_table(lines: list[str]) -> list[list[Any]]:
    """Parse markdown table into list of Paragraph rows."""
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import getSampleStyleSheet
    SS = getSampleStyleSheet()

    rows = []
    for line in lines:
        if re.match(r"^\s*\|[-: |]+\|\s*$", line):
            continue
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
    return rows


def _md_inline(text: str) -> str:
    """Convert inline markdown bold/italic to ReportLab XML tags."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", text)
    return text
