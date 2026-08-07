"""
GATE EE 2027 Revision Tracker & Error Analysis System
Scholvera Publications — Production Script (Final Version)

Book Specifications:
  Trim Size:  8 × 11 inches
  Interior:   Black & White
  Binding:    Paperback
  Pages:      ~201
  Publisher:  Scholvera Publications
  Contact:    scholvera.books@gmail.com

Font Strategy (Pothi.com / print-service compatible):
  All fonts are embedded TrueType subsets — no unembedded standard Type1 fonts.
  Liberation Sans (metric-compatible Helvetica substitute) is used for all body
  and heading text. DejaVu Sans is used for the hollow checkbox glyph U+2610.
  After PDF generation, a post-processing step strips any ghost Helvetica/Symbol
  declarations that ReportLab adds to page resource dictionaries by default.

Section Structure:
  Page 1:  Cover
  Page 2:  Copyright (7 legal sections)
  Page 3:  Publication Details (dedicated page)
  Page 4:  Table of Contents (with page numbers)
  Page 5+: Welcome, How To Use, Annual Dashboard, Roadmap, Preparation Profile
  Section 1  — Master Syllabus Dashboard (11 subjects)
  Section 2  — Formula Mastery Log
  Section 3  — PYQ Tracker (subject-wise, 5-page reattempt tracker)
  Section 4  — Error Analysis Logbook (8 pages)
  Section 5  — Mock Test Analytics (15 worksheets)
  Section 6  — Revision Cycle Tracker (8 pages)
  Section 7  — 90-Day Sprint Planner (13 weekly reviews)
  Section 8  — Monthly Review (9 months: Jun 2026 – Feb 2027)
  Section 9  — AIR Progress Dashboard
  Section 10 — Final 30-Day Countdown
  Section 11 — Exam Week Checklist
  Section 12 — Final Reflection

Key Design Rules:
  - All table rowHeights use None (auto) to prevent text overflow
  - notes_block() wraps H4 heading + ruled_lines in KeepTogether
  - _SectionMarker flowable records section names per page at render time
    (prevents running header showing wrong section on all pages)
  - section_divider() has no leading PageBreak; caller adds it
  - subject_divider() has no leading PageBreak; subject loop manages separation
  - Countdown phase loop: PageBreak at END of each phase, not start
  - mock_worksheet(n): [PageBreak()] if n > 1 else []
  - weekly_review(week_n,...): [PageBreak()] if week_n > 1 else []

Output:
  /mnt/user-data/outputs/GATE_CS_2027_Premium_Workbook_8x11.pdf

Post-processing (run after doc.build()):
  Strips ghost Helvetica/Symbol font declarations from page resource dicts
  using pypdf, then verifies with pdffonts that all fonts are embedded.
"""

from reportlab.lib.pagesizes import letter
# 8×11 page: override letter (8.5×11) with custom 8×11 dimensions
_PAGE_8x11 = (8*72, 11*72)  # 576pt × 792pt
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register DejaVu for hollow checkbox glyph U+2610
pdfmetrics.registerFont(TTFont('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))

# Register Liberation Sans — metric-compatible Helvetica substitute.
# Unlike Helvetica (a PDF standard type-1 font), TTF fonts are embedded
# as subsets by ReportLab, satisfying Pothi.com / print-service requirements.
_LS  = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
_LSB = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
_LSI = '/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf'
_LSBI= '/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf'
pdfmetrics.registerFont(TTFont('LS',    _LS))
pdfmetrics.registerFont(TTFont('LS-B',  _LSB))
pdfmetrics.registerFont(TTFont('LS-I',  _LSI))
pdfmetrics.registerFont(TTFont('LS-BI', _LSBI))
# Register font family so italic/bold styles resolve correctly
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily('LS', normal='LS', bold='LS-B', italic='LS-I', boldItalic='LS-BI')

# ─── PAGE & MARGIN CONSTANTS ───────────────────────────────────────────────
PW, PH = _PAGE_8x11  # 576pt × 792pt (8×11 inch)
INNER  = 1.0 * inch
OUTER  = 0.75 * inch
TOP    = 0.75 * inch
BOT    = 0.75 * inch
HDR_H  = 0.35 * inch
FTR_H  = 0.30 * inch

BODY_W = PW - INNER - OUTER
BODY_H = PH - TOP - BOT - HDR_H - FTR_H

BLACK  = colors.black
LGRAY  = colors.HexColor("#B0B0B0")
DGRAY  = colors.HexColor("#404040")
MGRAY  = colors.HexColor("#686868")
XGRAY  = colors.HexColor("#F2F2F2")

# Hollow checkbox character (renders correctly with DejaVu)
CHK = "\u2610"   # ☐

# ─── SECTION TRACKING ──────────────────────────────────────────────────────
# We record the section name per page using a custom Flowable that fires
# during the build pass, writing into a dict keyed by story-element index.
# At render time, _draw_hf walks the doc's page-to-section map.

_page_sections = {}   # page_number -> section_name

from reportlab.platypus import Flowable as _BaseFlowable

class _SectionMarker(_BaseFlowable):
    """Zero-height flowable that records which section starts on this page."""
    def __init__(self, name):
        _BaseFlowable.__init__(self)
        self.name = name
        self.width = 0
        self.height = 0
    def draw(self):
        page = self.canv.getPageNumber()
        _page_sections[page] = self.name
    def wrap(self, aw, ah):
        return 0, 0

def set_section(name):
    """Insert a marker flowable AND return it so callers can append it."""
    return _SectionMarker(name)

# ─── CANVAS CALLBACKS ──────────────────────────────────────────────────────
def _draw_hf(canvas, doc):
    # Suppress header/footer on cover (p1) and copyright (p2)
    if doc.page <= 2:
        return
    canvas.saveState()
    pn = doc.page
    # Find the most recent section name at or before this page
    sec = ""
    for p in range(pn, 0, -1):
        if p in _page_sections:
            sec = _page_sections[p]
            break
    y_hdr = PH - TOP + 6
    canvas.setFont("LS", 7.5)
    canvas.setFillColor(DGRAY)
    canvas.drawString(INNER, y_hdr, "GATE EE 2027  \u00b7  Revision Tracker & Error Analysis System")
    if sec:
        canvas.drawRightString(PW - OUTER, y_hdr, sec)
    canvas.setStrokeColor(LGRAY)
    canvas.setLineWidth(0.5)
    canvas.line(INNER, y_hdr - 4, PW - OUTER, y_hdr - 4)
    y_ftr = BOT - 18
    canvas.setFont("LS", 8)
    canvas.setFillColor(MGRAY)
    canvas.drawCentredString(PW / 2, y_ftr, f"\u2014  {pn}  \u2014")
    canvas.restoreState()

# ─── STYLES ────────────────────────────────────────────────────────────────
SS = getSampleStyleSheet()
# Override every base style to use embedded Liberation Sans.
# This ensures all inherited styles never reference unembedded Helvetica.
_FONT_MAP = {
    'Helvetica':            'LS',
    'Helvetica-Bold':       'LS-B',
    'Helvetica-Oblique':    'LS-I',
    'Helvetica-BoldOblique':'LS-BI',
}
for _s in SS.byName.values():
    if hasattr(_s, 'fontName') and _s.fontName in _FONT_MAP:
        _s.fontName = _FONT_MAP[_s.fontName]

def sty(name, **kw):
    base = kw.pop("parent", "Normal")
    return ParagraphStyle(name, parent=SS[base], **kw)

BODY   = sty("BODY",   fontSize=9.5, leading=15, spaceAfter=6, fontName="LS")
BODYJ  = sty("BODYJ",  fontSize=9.5, leading=15, alignment=TA_JUSTIFY, spaceAfter=6, fontName="LS")
SMALL  = sty("SMALL",  fontSize=8,   leading=12, textColor=DGRAY, fontName="LS")
LABEL  = sty("LABEL",  fontSize=8,   leading=11, textColor=DGRAY, spaceAfter=2, fontName="LS")
H1     = sty("H1",  parent="Heading1", fontSize=22, leading=28, alignment=TA_CENTER,
              spaceBefore=0, spaceAfter=10, textColor=BLACK, fontName="LS-B")
H2     = sty("H2",  parent="Heading2", fontSize=14, leading=20, alignment=TA_CENTER,
              spaceBefore=4, spaceAfter=8, textColor=BLACK, fontName="LS-B")
H3     = sty("H3",  parent="Heading3", fontSize=11, leading=16,
              spaceBefore=10, spaceAfter=4, textColor=BLACK, fontName="LS-B")
H4     = sty("H4",  parent="Heading4", fontSize=9.5, leading=14,
              spaceBefore=6, spaceAfter=3, textColor=BLACK, fontName="LS-B")
CAP    = sty("CAP",  fontSize=8, leading=11, fontName="LS-B",
              textColor=DGRAY, spaceBefore=0, spaceAfter=2)
CVR_TITLE = sty("CVR_TITLE", fontSize=36, leading=44, alignment=TA_CENTER,
                 fontName="LS-B", spaceAfter=8)
CVR_SUB   = sty("CVR_SUB",   fontSize=16, leading=22, alignment=TA_CENTER,
                 fontName="LS", spaceAfter=6)
CVR_TAG   = sty("CVR_TAG",   fontSize=13, leading=20, alignment=TA_CENTER,
                 fontName="LS", textColor=DGRAY, spaceAfter=4)
CVR_FOOT  = sty("CVR_FOOT",  fontSize=9, leading=14, alignment=TA_CENTER,
                 fontName="LS", textColor=MGRAY)
DIV_SECT  = sty("DIV_SECT", fontSize=11, leading=14, alignment=TA_CENTER,
                 fontName="LS-B", textColor=MGRAY, spaceAfter=4, spaceBefore=0)
DIV_TITLE = sty("DIV_TITLE", fontSize=30, leading=38, alignment=TA_CENTER,
                 fontName="LS-B", textColor=BLACK, spaceAfter=12)
DIV_TAG   = sty("DIV_TAG",   fontSize=13, leading=20, alignment=TA_CENTER,
                 fontName="LS", textColor=DGRAY, spaceAfter=6)

# ─── HELPERS ───────────────────────────────────────────────────────────────
def HR(width=BODY_W, thick=0.5, color=LGRAY, space=4):
    return HRFlowable(width=width, thickness=thick, color=color,
                      spaceAfter=space, spaceBefore=space)

def SP(h=6):
    return Spacer(1, h)

def P(text, style=BODY):
    return Paragraph(text, style)

# Use DejaVu font for checkbox character in Paragraph
def cbP(text, style=BODY):
    """Paragraph where CHK renders as hollow box via DejaVu font."""
    text = text.replace(CHK, f'<font name="DejaVu">{CHK}</font>')
    return Paragraph(text, style)

def ruled_lines(n=8, label=None):
    rows = []
    if label:
        rows.append([Paragraph(label, CAP)])
    for _ in range(n):
        rows.append([""])
    col_w = [BODY_W]
    rh = [12] + [18]*n if label else [18]*n
    t = Table(rows, colWidths=col_w, rowHeights=rh)
    style_cmds = [
        ("LINEBELOW",  (0, 1 if label else 0), (-1, -1), 0.5, LGRAY),
        ("TOPPADDING", (0,0),(-1,-1), 0),
        ("BOTTOMPADDING",(0,0),(-1,-1), 0),
        ("LEFTPADDING",(0,0),(-1,-1), 2),
        ("RIGHTPADDING",(0,0),(-1,-1), 0),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t

def notes_block(heading_text, heading_style, n_lines, extra_space=4):
    """Return a KeepTogether block: heading + ruled lines, kept on same page."""
    from reportlab.platypus import KeepTogether
    elements = [
        P(heading_text, heading_style),
        ruled_lines(n_lines),
    ]
    if extra_space:
        elements.append(SP(extra_space))
    return KeepTogether(elements)

def checkbox_list(items):
    rows = [[cbP(f"{CHK}  {item}", BODY)] for item in items]
    t = Table(rows, colWidths=[BODY_W])
    t.setStyle(TableStyle([
        ("TOPPADDING",   (0,0),(-1,-1), 1),
        ("BOTTOMPADDING",(0,0),(-1,-1), 1),
        ("LEFTPADDING",  (0,0),(-1,-1), 4),
    ]))
    return t

def two_col_checkbox(items_left, items_right):
    rows = []
    for a, b in zip(items_left, items_right):
        rows.append([
            cbP(f"{CHK}  {a}", BODY),
            cbP(f"{CHK}  {b}", BODY),
        ])
    cw = [BODY_W * 0.5] * 2
    t = Table(rows, colWidths=cw)
    t.setStyle(TableStyle([
        ("TOPPADDING",   (0,0),(-1,-1), 1),
        ("BOTTOMPADDING",(0,0),(-1,-1), 1),
        ("LEFTPADDING",  (0,0),(-1,-1), 4),
    ]))
    return t

def field_table(fields, label_w=2.2*inch):
    rows = [[Paragraph(f, LABEL), ""] for f in fields]
    cw = [label_w, BODY_W - label_w]
    t = Table(rows, colWidths=cw)
    t.setStyle(TableStyle([
        ("LINEBELOW",     (0,0),(-1,-1), 0.5, LGRAY),
        ("LINEBELOW",     (0,0),(0,-1),  0.4, colors.white),
        ("TOPPADDING",    (0,0),(-1,-1), 2),
        ("BOTTOMPADDING", (0,0),(-1,-1), 0),
        ("LEFTPADDING",   (0,0),(-1,-1), 2),
        ("VALIGN",        (0,0),(-1,-1), "BOTTOM"),
        ("FONTNAME",      (0,0),(0,-1),  "LS-B"),
        ("FONTSIZE",      (0,0),(0,-1),  8),
        ("TEXTCOLOR",     (0,0),(0,-1),  DGRAY),
    ]))
    return t

def tracker_table(subtopics):
    """Tracker table — auto row heights to prevent overflow."""
    columns = ["Subtopic", "Done", "Rev 1", "Rev 2", "Rev 3", "PYQ", "Mock", "Conf."]
    header = [Paragraph(c, CAP) for c in columns]
    rows = [header]
    for st in subtopics:
        row = [Paragraph(st, BODY)]
        for _ in range(6):  # Done Rev1 Rev2 Rev3 PYQ Mock
            row.append(cbP(CHK, CAP))
        row.append("")  # Conf
        rows.append(row)

    first_w = 2.5 * inch
    last_w  = 0.65 * inch
    mid_w   = (BODY_W - first_w - last_w) / 6
    cw = [first_w] + [mid_w]*6 + [last_w]

    # Use None for auto row height to prevent overflow
    t = Table(rows, colWidths=cw, rowHeights=[None] + [None]*len(subtopics))
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
        ("LINEBELOW",     (0,0),(-1,0),  0.8, LGRAY),
        ("LINEBELOW",     (0,1),(-1,-1), 0.5, LGRAY),
        ("LINEBEFORE",    (0,0),(-1,-1), 0.5, LGRAY),
        ("LINEAFTER",     (-1,0),(-1,-1),0.5, LGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 4),
        ("BOTTOMPADDING", (0,0),(-1,-1), 4),
        ("LEFTPADDING",   (0,0),(-1,-1), 4),
        ("ALIGN",         (1,1),(-2,-1), "CENTER"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("FONTNAME",      (0,0),(-1,0),  "LS-B"),
        ("FONTSIZE",      (0,0),(-1,0),  7.5),
    ]))
    return t

def subject_summary_table():
    metrics = ["Topics Completed %", "PYQ Coverage %", "Average Confidence",
               "Strong Areas", "Weak Areas", "Next Revision Date", "Key Notes"]
    rows = [[Paragraph(m, LABEL), ""] for m in metrics]
    cw = [2.5*inch, BODY_W - 2.5*inch]
    rh = [None, None, None, None, None, None, None]
    t = Table(rows, colWidths=cw, rowHeights=rh)
    t.setStyle(TableStyle([
        ("LINEBELOW",     (0,0),(-1,-1), 0.5, LGRAY),
        ("BACKGROUND",    (0,0),(0,-1),  XGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 2),
        ("BOTTOMPADDING", (0,0),(-1,-1), 2),
        ("LEFTPADDING",   (0,0),(-1,-1), 4),
        ("FONTNAME",      (0,0),(0,-1),  "LS-B"),
        ("FONTSIZE",      (0,0),(0,-1),  8),
        ("TEXTCOLOR",     (0,0),(0,-1),  DGRAY),
    ]))
    return t

# ─── DOCUMENT ──────────────────────────────────────────────────────────────
OUTPUT = "/mnt/user-data/outputs/GATE_EE_2027_Premium_Workbook_8x11.pdf"

doc = SimpleDocTemplate(
    OUTPUT,
    pagesize=_PAGE_8x11,
    leftMargin=INNER,
    rightMargin=OUTER,
    topMargin=TOP + HDR_H,
    bottomMargin=BOT + FTR_H,
    title="GATE EE 2027 Revision Tracker & Error Analysis System (8x11)",
    author="Scholvera Publications",
)

story = []

# ─── DIVIDERS ──────────────────────────────────────────────────────────────
def section_divider(section_num, section_name, tagline):
    # No leading PageBreak — the previous section always ends with PageBreak already
    s = [set_section(section_name), SP(1.8*inch)]
    if section_num:
        s.append(P(f"SECTION  {section_num}", DIV_SECT))
        s.append(SP(8))
    s.append(HR(BODY_W, 1.5, BLACK))
    s.append(SP(12))
    s.append(P(section_name.upper(), DIV_TITLE))
    s.append(SP(12))
    s.append(HR(BODY_W, 1.5, BLACK))
    s.append(SP(20))
    for line in tagline.split("\n"):
        s.append(P(line.strip(), DIV_TAG))
    s.append(PageBreak())
    return s

def subject_divider(subject_name, tagline, weightage, overview_note, subject_fields):
    """
    Subject name + overview on their own dedicated page (nothing else).
    Ends with PageBreak so tracker content starts on a fresh page.
    """
    s = []
    s.append(SP(0.6*inch))
    s.append(HR(BODY_W, 0.8, LGRAY))
    s.append(SP(10))
    s.append(P(subject_name.upper(), H1))
    s.append(SP(6))
    s.append(P(tagline, DIV_TAG))
    s.append(SP(8))
    s.append(P(f"Expected Weightage:  {weightage}", H3))
    s.append(SP(10))
    s.append(HR(BODY_W, 0.8, LGRAY))
    s.append(SP(16))
    # Subject overview on same dedicated page
    s.append(P("Subject Overview", H3))
    s.append(HR(thick=0.4))
    s.append(SP(6))
    s.append(field_table([
        "Expected Weightage", "Target Confidence (1–10)",
        "Target Completion Date", "Current Confidence (1–10)", "Notes",
    ]))
    if overview_note:
        s.append(SP(6))
        s.append(P(overview_note, SMALL))
    s.append(SP(14))

    # ── Subject Reflection ────────────────────────────────────────────────────
    # Titled header bar
    _refl_hdr = Table(
        [[Paragraph("Subject Reflection", sty("_sr_hdr", fontSize=9.5, leading=13,
                     fontName="LS-B", textColor=colors.white))],],
        colWidths=[BODY_W]
    )
    _refl_hdr.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), DGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 6),
        ("BOTTOMPADDING", (0,0),(-1,-1), 6),
        ("LEFTPADDING",   (0,0),(-1,-1), 10),
    ]))
    s.append(_refl_hdr)

    # Strong Areas + Weak Areas — two columns side by side
    _STY_RL = sty("_sr_lbl", fontSize=8, leading=11, fontName="LS-B", textColor=DGRAY)
    _half = BODY_W / 2 - 4

    _sw_t = Table([
        [Paragraph("Strong Areas", _STY_RL), Paragraph("Weak Areas", _STY_RL)],
        ["", ""],
        ["", ""],
    ], colWidths=[_half, _half], rowHeights=[14, 22, 22])
    _sw_t.setStyle(TableStyle([
        ("LINEBELOW",     (0,1),(-1,-1), 0.5, LGRAY),
        ("LINEAFTER",     (0,0),(0,-1),  0.5, LGRAY),
        ("BOX",           (0,0),(-1,-1), 0.5, LGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 2),
        ("BOTTOMPADDING", (0,0),(-1,-1), 2),
        ("LEFTPADDING",   (0,0),(-1,-1), 6),
        ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
    ]))
    s.append(_sw_t)
    s.append(SP(2))

    # Three revision dates in a row
    _rev_hdr = [Paragraph(c, _STY_RL) for c in
                ["Rev 1 Date", "Rev 2 Date", "Rev 3 Date"]]
    _rev_val = ["", "", ""]
    _rev_t = Table([_rev_hdr, _rev_val],
                   colWidths=[BODY_W/3]*3, rowHeights=[14, 22])
    _rev_t.setStyle(TableStyle([
        ("LINEBELOW",     (0,1),(-1,-1), 0.5, LGRAY),
        ("LINEAFTER",     (0,0),(-2,-1), 0.5, LGRAY),
        ("BOX",           (0,0),(-1,-1), 0.5, LGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 2),
        ("BOTTOMPADDING", (0,0),(-1,-1), 2),
        ("LEFTPADDING",   (0,0),(-1,-1), 6),
        ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
        ("ALIGN",         (0,0),(-1,0),  "CENTER"),
    ]))
    s.append(_rev_t)
    s.append(PageBreak())
    return s

# ══════════════════════════════════════════════════════════════════════════════
# COVER
# ══════════════════════════════════════════════════════════════════════════════
story.append(SP(1.5*inch))
story.append(P("GATE EE 2027", CVR_TITLE))
story.append(SP(10))
story.append(HR(BODY_W*0.6, 2, BLACK))
story.append(SP(12))
story.append(P("Revision Tracker &amp; Error Analysis System", CVR_SUB))
story.append(SP(24))
for tag in ["Track.", "Revise.", "Analyze.", "Improve."]:
    story.append(P(tag, CVR_TAG))
story.append(SP(36))
story.append(HR(BODY_W*0.5, 0.8, MGRAY))
story.append(SP(16))
story.append(P("Preparation Management Workbook for Serious GATE Aspirants", CVR_FOOT))
story.append(P("Scholvera Publications  \u00b7  8 \u00d7 11 in  \u00b7  Black &amp; White Interior", CVR_FOOT))

# ══════════════════════════════════════════════════════════════════════════════
# COPYRIGHT
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())

_CPY_HEAD = sty("_cpy_head", fontSize=8.5, leading=13, fontName="LS-B",
                 textColor=BLACK, spaceBefore=10, spaceAfter=2)
_CPY_BODY = sty("_cpy_body", fontSize=7.5, leading=12, textColor=DGRAY, spaceAfter=0, fontName="LS")

story.append(SP(0.35*inch))
story.append(P("COPYRIGHT NOTICE", _CPY_HEAD))
story.append(P(
    "Copyright \u00a9 2026 Scholvera Publications. All rights reserved.",
    _CPY_BODY))
story.append(P(
    "This workbook and all its contents \u2014 including but not limited to text, tables, worksheets, "
    "tracker layouts, section designs, and organisational frameworks \u2014 are the original intellectual "
    "property of the author and are protected under the Indian Copyright Act, 1957, and applicable "
    "international copyright treaties including the Berne Convention.",
    _CPY_BODY))

story.append(P("ALL RIGHTS RESERVED", _CPY_HEAD))
story.append(P(
    "No part of this publication may be reproduced, copied, scanned, photographed, stored in a "
    "retrieval system, transmitted, distributed, or used in any form or by any means \u2014 electronic, "
    "mechanical, photocopying, recording, or otherwise \u2014 without the prior written permission of "
    "the author. This prohibition extends to:",
    _CPY_BODY))
for item in [
    "Reproduction of individual worksheets or pages, whether in whole or in part",
    "Digital scanning or photographing of pages for redistribution",
    "Uploading any portion of this workbook to any website, platform, cloud service, or social media",
    "Creating derivative works based on the structure, design, or content of this workbook",
    "Reselling, sublicensing, renting, or lending for commercial purposes",
]:
    story.append(P(f"\u2022  {item}", _CPY_BODY))

story.append(P("EDUCATIONAL &amp; PERSONAL USE LIMITATION", _CPY_HEAD))
story.append(P(
    "This workbook is licensed for personal, single-user preparation use only. Institutional use, "
    "classroom reproduction, coaching centre distribution, or bulk photocopying without a separate "
    "written licence from the author is strictly prohibited and constitutes copyright infringement "
    "under the Indian Copyright Act, 1957, which may attract civil and criminal penalties.",
    _CPY_BODY))

story.append(P("NO AFFILIATION DISCLAIMER", _CPY_HEAD))
story.append(P(
    "This publication is an independent preparation tool created solely to assist students in "
    "organising their GATE exam preparation. It is not affiliated with, endorsed by, sponsored by, "
    "or connected to the Indian Institute of Technology (IIT) system, the Indian Institute of "
    "Science (IISc), the National Coordination Board \u2013 GATE, the Ministry of Education "
    "(Government of India), or any official GATE organising institute. \u201cGATE\u201d is a registered "
    "examination administered by the IITs and IISc on behalf of the Government of India. Use of "
    "the term \u201cGATE\u201d in this workbook refers descriptively to that examination for identification "
    "purposes only, and does not imply any official relationship.",
    _CPY_BODY))

story.append(P("NO RESULTS GUARANTEE", _CPY_HEAD))
story.append(P(
    "The strategies, frameworks, revision schedules, and preparation systems presented in this "
    "workbook are based on general academic planning best practices. The author makes no "
    "representation, warranty, or guarantee \u2014 express or implied \u2014 that use of this workbook "
    "will result in qualifying GATE, achieving a particular All India Rank, gaining admission to "
    "any institution, or securing employment. Individual results depend entirely on the student's "
    "effort, aptitude, preparation quality, and examination performance. The author shall not be "
    "liable for any academic outcome, loss, or damage arising from the use of this workbook.",
    _CPY_BODY))

story.append(P("ACCURACY DISCLAIMER", _CPY_HEAD))
story.append(P(
    "While every reasonable effort has been made to ensure the accuracy of syllabus coverage, "
    "subject weightages, and preparation guidance at the time of publication, GATE syllabi and "
    "examination patterns are subject to change at the discretion of the organising authority. "
    "The author accepts no responsibility for any discrepancy arising from post-publication changes "
    "to the official GATE syllabus or examination structure. Readers are advised to verify current "
    "syllabus details at the official GATE website.",
    _CPY_BODY))

story.append(P("TRADEMARK NOTICE", _CPY_HEAD))
story.append(P(
    "All trademarks, brand names, examination names, and institutional names referenced in this "
    "workbook are the property of their respective owners. Their use in this publication is purely "
    "descriptive and does not constitute endorsement, affiliation, or sponsorship.",
    _CPY_BODY))

# ══════════════════════════════════════════════════════════════════════════════
# PUBLICATION DETAILS — page 3 (dedicated page)
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(SP(0.35*inch))
story.append(P("PUBLICATION DETAILS", _CPY_HEAD))
for line in [
    "Publisher: Scholvera Publications",
    "First Edition: 2026",
    "Published by Scholvera Publications",
    "Printed on demand (Paperback Edition)",
    "Trim Size: 8 \u00d7 11 inches  \u00b7  Black &amp; White Interior  \u00b7  Paperback",
    "Printed in India",
    "For permissions, licensing enquiries, or bulk orders, contact: scholvera.books@gmail.com",
]:
    story.append(P(line, _CPY_BODY))

# ══════════════════════════════════════════════════════════════════════════════
# TABLE OF CONTENTS
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(set_section("Table of Contents"))
story.append(P("TABLE OF CONTENTS", H1))
story.append(SP(4))
story.append(HR())
story.append(SP(8))
# TOC rendered as a dot-leader table with approximate page numbers.
# Page numbers will be close; exact numbers depend on content reflow.
_TOC_STYLE_TITLE = sty("_toc_title", fontSize=9.5, leading=15, fontName="LS")
_TOC_STYLE_SEC   = sty("_toc_sec",   fontSize=9.5, leading=15, fontName="LS-B")
_TOC_STYLE_PG    = sty("_toc_pg",    fontSize=9.5, leading=15, alignment=TA_RIGHT,
                         fontName="LS", textColor=DGRAY)
toc_items = [
    ("Welcome to Your GATE Journey",              False,  5),
    ("How To Use This Workbook",                  False,  6),
    ("Annual Preparation Dashboard",              False,  8),
    ("GATE Preparation Roadmap",                  False,  9),
    ("Preparation Profile",                       False, 10),
    ("SECTION 1   \u2014  Master Syllabus Dashboard",    True, 11),
    ("SECTION 2   \u2014  Formula Mastery Log",          True, 48),
    ("SECTION 3   \u2014  PYQ Tracker",                  True, 81),
    ("SECTION 4   \u2014  Error Analysis Logbook",       True, 111),
    ("SECTION 5   \u2014  Mock Test Analytics",          True, 120),
    ("SECTION 6   \u2014  Revision Cycle Tracker",       True, 154),
    ("SECTION 7   \u2014  90-Day Sprint Planner",        True, 163),
    ("SECTION 8   \u2014  Monthly Review",               True, 177),
    ("SECTION 9   \u2014  AIR Progress Dashboard",       True, 187),
    ("SECTION 10  \u2014  Final 30-Day Countdown",       True, 191),
    ("SECTION 11  \u2014  Exam Week Checklist",          True, 198),
    ("SECTION 12  \u2014  Final Reflection",             True, 201),
]
story.append(SP(6))
for title, is_section, pg in toc_items:
    tstyle = _TOC_STYLE_SEC if is_section else _TOC_STYLE_TITLE
    row = [[Paragraph(title, tstyle), Paragraph(str(pg), _TOC_STYLE_PG)]]
    toc_t = Table(row, colWidths=[BODY_W - 0.6*inch, 0.6*inch])
    toc_t.setStyle(TableStyle([
        ("TOPPADDING",(0,0),(-1,-1), 2 if is_section else 1),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2 if is_section else 1),
        ("LEFTPADDING",(0,0),(-1,-1), 8 if not is_section else 0),
        ("RIGHTPADDING",(0,0),(-1,-1), 0),
        ("LINEBELOW",(0,0),(-1,-1), 0.3, LGRAY) if not is_section else ("LINEBELOW",(0,0),(-1,-1), 0, colors.white),
    ]))
    if is_section:
        story.append(SP(4))
    story.append(toc_t)

# ══════════════════════════════════════════════════════════════════════════════
# WELCOME
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(set_section("Welcome"))
story.append(P("Welcome to Your GATE Journey", H2))
story.append(HR())
story.append(SP(6))
for t in [
    "GATE preparation is not only about studying harder \u2014 it is about revising smarter, "
    "analyzing weaknesses honestly, and improving consistently.",
    "This workbook transforms your preparation into a structured, measurable, and "
    "high-performance system. Every top ranker follows a proven process: systematic syllabus "
    "completion, multiple revision cycles, deep PYQ analysis, honest error tracking, "
    "mock-based performance improvement, and consistency monitoring.",
    "Inside this workbook, you will build a complete preparation management system that covers "
    "every aspect of GATE EE readiness \u2014 from first-pass learning through final exam day.",
]:
    story.append(P(t, BODYJ))
    story.append(SP(4))

story.append(SP(8))
story.append(P("What Top Rankers Do Differently", H3))
story.append(HR(thick=0.4))
habits = [
    "Track every subject and topic systematically",
    "Complete multiple spaced revision cycles",
    "Analyze every mistake scientifically",
    "Improve mock performance with each iteration",
    "Build formula retention through active recall",
    "Strengthen weak areas before they become liabilities",
    "Measure preparation consistency week by week",
    "Optimize strategy based on real performance data",
]
_FILLED_SQ = '\u25a0'  # ■ BLACK SQUARE
_habits_rows = [[Paragraph(
    f'<font name="DejaVu">{_FILLED_SQ}</font>  {item}', BODY
)] for item in habits]
_habits_t = Table(_habits_rows, colWidths=[BODY_W])
_habits_t.setStyle(TableStyle([
    ("TOPPADDING",   (0,0),(-1,-1), 1),
    ("BOTTOMPADDING",(0,0),(-1,-1), 1),
    ("LEFTPADDING",  (0,0),(-1,-1), 4),
]))
story.append(_habits_t)
story.append(SP(12))
story.append(HR(thick=0.4))
story.append(SP(6))
for line in [
    "Consistency beats intensity.",
    "Revision beats rereading.",
    "Analysis beats blind practice.",
    "Small daily improvements create massive rank improvements.",
]:
    story.append(P(f"<i>{line}</i>", sty(f"ic{line[:4]}", fontSize=10, leading=16, fontName="LS-I",
                                          alignment=TA_CENTER, spaceAfter=4)))

# ══════════════════════════════════════════════════════════════════════════════
# HOW TO USE
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(set_section("How To Use This Workbook"))
story.append(P("How To Use This Workbook", H2))
story.append(HR())
story.append(SP(6))

HOW_TO = [
    ("1.  Syllabus Tracking  (Section 1)", [
        "Open the Master Syllabus Dashboard at the start of each study session.",
        "For every subtopic, tick the checkboxes in order: Done \u2192 Rev 1 \u2192 Rev 2 \u2192 Rev 3 \u2192 PYQ \u2192 Mock.",
        "Update the Confidence score (1\u201310) honestly after each revision \u2014 never inflate it.",
        "Use the Subject Overview fields to set a target completion date per subject.",
        "Use the Subject Reflection block on each subject page to log Strong and Weak Areas.",
    ]),
    ("2.  Formula Mastery Log  (Section 2)", [
        "Open this section immediately after completing each subject in Section 1.",
        "Write each formula yourself in the Formula column \u2014 do not copy-paste or read passively. Active writing builds recall.",
        "Write the condition in which the formula applies in the next column.",
        "After each revision cycle, do a blank-paper recall test. Tick Rev 1 / Rev 2 / Rev 3 only if you recalled correctly without looking.",
        "Flag any formula you got wrong in a mock or PYQ \u2014 add it to the Weak Formula List at the bottom of each subject page.",
        "Use the Derivation Tracker to practise reproducing key derivations from memory \u2014 GATE EE tests derivation steps, not just results.",
        "Run the Master Formula Recall Test (last page of this section) before every mock as a warm-up check.",
    ]),
    ("3.  Revision Cycles  (Section 6)", [
        "Rev 1:  Revise within 3 days of first learning a topic. Focus on understanding.",
        "Rev 2:  Revise within 10 days. Focus on retention and formula recall.",
        "Rev 3:  Revise within 30 days. Focus on speed and application.",
        "Record Retention % after every revision in the Revision Cycle Tracker.",
        "Any topic with Retention below 70% after Rev 2 must be scheduled for an extra pass.",
    ]),
    ("4.  PYQ Analysis  (Section 3)", [
        "Section 3 is organised subject-wise. Solve all PYQs for one complete subject before moving to the next.",
        "Each subject has 3 dedicated session slots. Use Session 1 for initial attempt, Session 2 after Rev 2, Session 3 in the final sprint.",
        "In each session: record Attempted, Correct, Wrong, Accuracy %, and Marks Scored.",
        "After every session, tick the mistake-type checkboxes and write the Key Insight.",
        "Use the Topic-wise PYQ Log to track accuracy per topic \u2014 this shows exactly which topics need more work.",
        "Flag topics with accuracy below 60% in the Reattempt column and revisit them within 7 days.",
        "Transfer all flagged questions to the Cross-Subject Reattempt Tracker for consolidated review.",
    ]),
    ("5.  Error Logging  (Section 4)", [
        "Log every mistake within 24 hours \u2014 fresh context is essential for honest classification.",
        "Classify each error: Concept, Formula, Calculation, Silly Mistake, Time Pressure, or Guessing.",
        "Review the full logbook every Sunday. Look for repeated error types in the same topic.",
        "Any topic that appears 3+ times in the log should be moved to your top revision priority.",
    ]),
    ("6.  Mock Analytics  (Section 5)", [
        "Complete a Mock Review Worksheet immediately after every mock \u2014 do not wait.",
        "Fill the Section-wise Performance table to identify your weakest subjects per mock.",
        "After every 5 mocks, complete the Performance Trend page and plot your score trajectory.",
        "Before the next mock, re-read your Strategy For Next Mock notes from the previous worksheet.",
    ]),
    ("7.  Sprint Planning  (Section 7)", [
        "At the start of each week, fill in the Weekly Targets vs Actual table with specific subjects and hours.",
        "Every Sunday, complete the Weekly Review \u2014 record Wins, Weak Topics, and the full Action Plan.",
        "The Action Plan section has 10 lines \u2014 use them to write a detailed, specific plan for the coming week.",
        "Do not carry forward unfinished targets without acknowledging them in Weak Topics first.",
    ]),
]
_STY_HOW_TITLE = sty("_how_title", fontSize=10, leading=14, fontName="LS-B",
                         spaceBefore=6, spaceAfter=2)
_STY_HOW_PT    = sty("_how_pt",    fontSize=8.5, leading=13, spaceAfter=1, fontName="LS")
for title, points in HOW_TO:
    story.append(P(title, _STY_HOW_TITLE))
    for pt in points:
        story.append(P(f"\u2022  {pt}", _STY_HOW_PT))
    story.append(SP(3))

# ══════════════════════════════════════════════════════════════════════════════
# ANNUAL DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(set_section("Annual Preparation Dashboard"))
story.append(P("Annual Preparation Dashboard", H2))
story.append(HR())
story.append(SP(8))

months = ["March","April","May","June","July","August",
          "September","October","November","December","January","February"]
hdr = [Paragraph(c, CAP) for c in
       ["Month","Target Hours","Actual Hours","Syllabus %","Mock Score","Notes"]]
rows = [hdr] + [[Paragraph(m, BODY),"","","","",""] for m in months]
cw = [1.4*inch,1.1*inch,1.1*inch,1.0*inch,1.0*inch,BODY_W-5.6*inch]
t = Table(rows, colWidths=cw, rowHeights=[None]+[22]*12)
t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,DGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ("LEFTPADDING",(0,0),(-1,-1),5),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
    ("ALIGN",(1,1),(-2,-1),"CENTER"),
]))
story.append(t)
story.append(SP(12))
story.append(notes_block("Reflection &amp; Annual Goals", H4, 4))

# ══════════════════════════════════════════════════════════════════════════════
# GATE ROADMAP
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(set_section("GATE Preparation Roadmap"))
story.append(P("GATE Preparation Roadmap", H2))
story.append(HR())
story.append(SP(16))

roadmap_steps = [
    ("Foundation Building",
     "Study standard textbooks subject by subject. Build concept clarity before moving ahead. "
     "Focus especially on Electrical Machines, Power Systems, and Control Systems — the highest-weightage subjects."),
    ("Concept Building + PYQs (Concurrent)",
     "Complete each topic \u2192 immediately solve its PYQs. Do NOT wait until all subjects are done. "
     "Track accuracy topic-by-topic in Section 4. Flag formula-heavy topics for the Formula Mastery Log."),
    ("Formula Mastery Cycles",
     "Complete Rev 1 \u2192 Rev 2 \u2192 Rev 3 for every topic. "
     "After each revision, do a blank-paper formula recall test. Record retention %. "
     "Weak formulas go into the Weak Formula List for that subject."),
    ("Full Mock Tests",
     "Take timed full-length mocks once per week. "
     "Analyse every mock using Section 6 worksheets before the next one. "
     "Track section-wise accuracy — EE marks cluster heavily in 3\u20134 subjects."),
    ("Final Sprint  (Last 30 Days)",
     "Rapid subject-wise revision. Formula reinforcement via the Master Recall Test. "
     "PYQ reattempts for all flagged questions. Numerical accuracy over new learning."),
    ("Exam Day",
     "Execute with calm confidence. Trust your preparation system. "
     "You have tracked, revised, and analysed \u2014 now perform."),
]
_STY_ROADMAP_NUM = sty("_roadmap_num", fontSize=16, leading=20,
                        fontName="LS-B", alignment=TA_CENTER)
_STY_ROADMAP_DESC = sty("_roadmap_desc", fontSize=9.5, leading=15)
_STY_ROADMAP_ARR  = sty("_roadmap_arr",  fontSize=12, alignment=TA_CENTER,
                          textColor=MGRAY, spaceAfter=0, spaceBefore=0, leading=14)
_ROADMAP_TBL_STYLE = TableStyle([
    ("BOX",(0,0),(-1,-1),0.8,LGRAY),("BACKGROUND",(0,0),(0,0),XGRAY),
    ("ALIGN",(0,0),(0,0),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("LEFTPADDING",(0,0),(-1,-1),6),
    ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
])
_ARR_TBL_STYLE = TableStyle([
    ("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0),
    ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),
])
for i, (phase, desc) in enumerate(roadmap_steps):
    row = [[
        Paragraph(f"{i+1}", _STY_ROADMAP_NUM),
        Paragraph(f"<b>{phase}</b><br/><font size='8' color='#888888'>{desc}</font>",
                  _STY_ROADMAP_DESC),
    ]]
    ct = Table(row, colWidths=[0.45*inch, BODY_W-0.45*inch])
    ct.setStyle(_ROADMAP_TBL_STYLE)
    story.append(ct)
    if i < len(roadmap_steps)-1:
        arr_row = [[Paragraph("\u2193", _STY_ROADMAP_ARR)]]
        arr_t = Table(arr_row, colWidths=[BODY_W], rowHeights=[14])
        arr_t.setStyle(_ARR_TBL_STYLE)
        story.append(arr_t)

# ══════════════════════════════════════════════════════════════════════════════
# PREPARATION PROFILE — single compact page (no section divider)
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.append(set_section("Preparation Profile"))
story.append(P("Preparation Profile", H2))
story.append(HR())
story.append(SP(6))

# Two-column compact targets layout
_pp_left  = field_table(["Name","Target AIR","Target Score (out of 100)",
                          "Dream IIT / IISc","Dream PSU"], label_w=2.0*inch)
_pp_right = field_table(["Exam Date","Prep Start Date",
                          "Preferred M.Tech Programme",
                          "Backup Plan","City / State"], label_w=2.0*inch)
_pp_outer = Table([[_pp_left, _pp_right]],
                  colWidths=[BODY_W*0.5 - 6, BODY_W*0.5 - 6])
_pp_outer.setStyle(TableStyle([
    ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0),
    ("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(0,-1),12),
]))
story.append(_pp_outer)
story.append(SP(12))
story.append(P("Preparation Goals &amp; Milestones", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
goal_items = [
    "Complete Engineering Mathematics",
    "Complete Electric Circuits",
    "Complete Electromagnetic Fields",
    "Complete Signals & Systems",
    "Complete Electrical Machines",
    "Complete Power Systems",
    "Complete Control Systems",
    "Complete Power Electronics",
    "Complete Analog & Digital Electronics",
    "Complete Measurements & Instrumentation",
    "Complete General Aptitude",
    "Complete Rev 1 for all subjects",
    "Complete Rev 2 for all subjects",
    "Complete Rev 3 for all subjects",
    "Solve 5 years PYQs for all subjects",
    "Attempt first full-length mock",
    "Reach 60 marks on mock",
    "Reach 70 marks on mock",
    "Complete final 30-day countdown",
]
g_hdr = [Paragraph(c,CAP) for c in ["Milestone","Target Date","Completed"]]
g_rows = [g_hdr] + [
    [Paragraph(item,BODY),"",cbP(CHK,BODY)] for item in goal_items
]
g_cw = [BODY_W-2.2*inch, 1.4*inch, 0.8*inch]
gt = Table(g_rows, colWidths=g_cw, rowHeights=[None]+[None]*len(goal_items))
gt.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ("LEFTPADDING",(0,0),(-1,-1),5),
    ("ALIGN",(1,1),(-1,-1),"CENTER"),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
]))
story.append(gt)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — MASTER SYLLABUS DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("1", "Master Syllabus Dashboard",
    "Track Progress.\nImprove Retention.\nBuild Mastery."))

SUBJECTS = [
    {
        "name": "Engineering Mathematics",
        "tagline": "Master Concepts. Build Accuracy. Score Higher.",
        "weightage": "13 \u2013 15 Marks",
        "overview_note": "Engineering Mathematics carries significant weightage in GATE EE. "
                         "Focus on Linear Algebra, Calculus, Differential Equations, Complex Analysis, and Probability.",
        "groups": [
            ("Linear Algebra", [
                "Matrix Algebra","Systems of Linear Equations",
                "Eigenvalues &amp; Eigenvectors","Rank of a Matrix",
                "Determinants","LU Decomposition",
                "Cayley-Hamilton Theorem","Diagonalization",
            ]),
            ("Calculus", [
                "Limits &amp; Continuity","Partial Derivatives",
                "Maxima &amp; Minima","Definite &amp; Indefinite Integration",
                "Double &amp; Triple Integrals","Vector Calculus",
                "Gradient, Divergence &amp; Curl",
                "Green&#x2019;s / Stokes&#x2019; / Gauss&#x2019; Theorems",
            ]),
            ("Differential Equations", [
                "First-Order ODEs","Higher-Order Linear ODEs",
                "Homogeneous &amp; Non-Homogeneous Equations",
                "Laplace Transforms for ODEs",
                "Partial Differential Equations","Fourier Series",
            ]),
            ("Complex Analysis", [
                "Complex Numbers","Analytic Functions",
                "Cauchy-Riemann Equations","Contour Integration",
                "Residue Theorem","Taylor &amp; Laurent Series",
            ]),
            ("Probability &amp; Statistics", [
                "Sample Space &amp; Events","Conditional Probability","Bayes&#x2019; Theorem",
                "Random Variables","Binomial Distribution",
                "Poisson Distribution","Normal Distribution",
                "Mean, Variance &amp; Standard Deviation","Correlation &amp; Regression",
            ]),
            ("Numerical Methods", [
                "Solution of Nonlinear Equations","Newton-Raphson Method",
                "Numerical Integration (Trapezoidal &amp; Simpson&#x2019;s)",
                "Runge-Kutta Methods","Error Analysis",
            ]),
        ],
    },
    {
        "name": "Electric Circuits",
        "tagline": "Build Fundamentals. Improve Problem Solving. Score Maximum.",
        "weightage": "14 \u2013 16 Marks",
        "overview_note": "Electric Circuits is the highest-weightage core subject. "
                         "Master KVL/KCL, Thevenin/Norton, AC analysis, and transient circuits.",
        "groups": [
            ("Network Laws &amp; Theorems", [
                "KVL &amp; KCL","Mesh Analysis","Node Analysis",
                "Superposition Theorem","Thevenin&#x2019;s Theorem","Norton&#x2019;s Theorem",
                "Maximum Power Transfer","Source Transformation","Millman&#x2019;s Theorem",
            ]),
            ("Transient &amp; Steady-State Analysis", [
                "RC Transient Response","RL Transient Response","RLC Circuits",
                "Initial &amp; Final Conditions","Time Constants",
                "DC Steady-State Analysis","Step Response",
            ]),
            ("AC Circuit Analysis", [
                "Phasors &amp; Impedance","Power Factor",
                "Real, Reactive &amp; Apparent Power",
                "Series &amp; Parallel RLC","Resonance",
                "Three-Phase Circuits","Power in Three-Phase Systems",
            ]),
            ("Network Theorems &amp; Two-Port", [
                "Reciprocity Theorem","Two-Port Parameters (Z, Y, h, ABCD)",
                "Network Functions","Poles &amp; Zeros",
                "Driving Point Impedance","Duality in Networks",
            ]),
            ("Graph Theory for Circuits", [
                "Graph of a Network","Trees &amp; Co-trees",
                "Incidence Matrix","Tie-set &amp; Cut-set Analysis",
            ]),
        ],
    },
    {
        "name": "Electromagnetic Fields",
        "tagline": "Understand Fields. Solve Numericals. Master Applications.",
        "weightage": "6 \u2013 8 Marks",
        "overview_note": "Electromagnetic Fields is conceptually demanding. "
                         "Focus on Gauss Law, Biot-Savart Law, Faraday Law, and Maxwell equations.",
        "groups": [
            ("Electrostatics", [
                "Coulomb&#x2019;s Law","Electric Field Intensity","Electric Flux Density",
                "Gauss&#x2019;s Law","Electric Potential","Capacitance",
                "Laplace&#x2019;s &amp; Poisson&#x2019;s Equations","Energy in Electric Field",
            ]),
            ("Magnetostatics", [
                "Biot-Savart Law","Ampere&#x2019;s Law","Magnetic Flux Density",
                "Magnetic Vector Potential","Inductance",
                "Energy in Magnetic Field","Boundary Conditions",
            ]),
            ("Electromagnetic Induction &amp; Maxwell", [
                "Faraday&#x2019;s Law","Lenz&#x2019;s Law","Displacement Current",
                "Maxwell&#x2019;s Equations (Differential &amp; Integral)",
                "Continuity Equation","Poynting Vector",
            ]),
            ("Wave Propagation", [
                "Plane Waves in Free Space","Plane Waves in Lossy Media",
                "Reflection &amp; Refraction of EM Waves",
                "Standing Waves","Transmission Line Basics",
            ]),
        ],
    },
    {
        "name": "Signals &amp; Systems",
        "tagline": "Strengthen Signal Analysis. Master Transforms. Build Speed.",
        "weightage": "9 \u2013 11 Marks",
        "overview_note": "Signals and Systems is high-yield. CTFT, DTFT, Laplace, Z-Transform, "
                         "and LTI system properties are heavily tested.",
        "groups": [
            ("Signal Classification &amp; Operations", [
                "Continuous &amp; Discrete Time Signals",
                "Periodic &amp; Aperiodic Signals",
                "Energy &amp; Power Signals",
                "Unit Step, Impulse &amp; Ramp",
                "Signal Shifting, Scaling &amp; Reversal",
                "Even &amp; Odd Decomposition",
            ]),
            ("LTI Systems", [
                "Linearity &amp; Time-Invariance","Causality &amp; Stability",
                "Impulse Response &amp; Convolution",
                "Differential &amp; Difference Equations",
                "BIBO Stability","FIR &amp; IIR Systems",
            ]),
            ("Fourier Analysis", [
                "Fourier Series (CT)","CTFT &amp; Inverse CTFT",
                "DTFT &amp; Inverse DTFT",
                "Fourier Transform Properties","Parseval&#x2019;s Theorem",
                "Sampling Theorem &amp; Aliasing",
            ]),
            ("Laplace Transform", [
                "Bilateral &amp; Unilateral Laplace Transform",
                "Region of Convergence","Inverse Laplace Transform",
                "Laplace Transform Properties",
                "System Analysis using Laplace","Transfer Functions",
            ]),
            ("Z-Transform", [
                "Z-Transform Definition &amp; ROC",
                "Inverse Z-Transform","Z-Transform Properties",
                "System Analysis using Z-Transform",
                "Pole-Zero Analysis","Stability using Z-Transform",
            ]),
        ],
    },
    {
        "name": "Electrical Machines",
        "tagline": "Master Machine Analysis. Improve Numerical Accuracy. Score High.",
        "weightage": "12 \u2013 14 Marks",
        "overview_note": "Electrical Machines has the highest numerical density. "
                         "Focus on equivalent circuits, phasor diagrams, torque-speed characteristics, "
                         "and efficiency calculations.",
        "groups": [
            ("Transformers", [
                "Ideal Transformer","Equivalent Circuit of Transformer",
                "Phasor Diagram","OC &amp; SC Tests",
                "Voltage Regulation","Efficiency &amp; All-Day Efficiency",
                "Auto-Transformer","Three-Phase Transformers",
            ]),
            ("DC Machines", [
                "Construction &amp; EMF Equation",
                "DC Generator Types &amp; Characteristics",
                "DC Motor Types &amp; Characteristics",
                "Torque &amp; Speed Equations","Armature Reaction",
                "Speed Control of DC Motors",
                "Losses &amp; Efficiency","Swinburne&#x2019;s &amp; Hopkinson&#x2019;s Tests",
            ]),
            ("Three-Phase Induction Motor", [
                "Construction &amp; Working Principle",
                "Rotating Magnetic Field","Slip &amp; Slip-Speed",
                "Equivalent Circuit","Torque-Speed Characteristics",
                "Maximum Torque","Starting Methods",
                "Speed Control Methods","Losses &amp; Efficiency",
                "No-load &amp; Blocked Rotor Tests",
            ]),
            ("Single-Phase Induction Motor", [
                "Double Revolving Field Theory",
                "Types of Single-Phase Motors",
                "Capacitor-Start &amp; Capacitor-Run Motors",
                "Shaded Pole Motor",
            ]),
            ("Synchronous Machines", [
                "Construction &amp; EMF Equation",
                "Synchronous Generator Equivalent Circuit",
                "Voltage Regulation","Synchronous Motor Operation",
                "V-Curves","Parallel Operation of Alternators",
                "Short Circuit Ratio",
                "Salient Pole Machine &amp; Two-Reaction Theory",
            ]),
        ],
    },
    {
        "name": "Power Systems",
        "tagline": "Understand Power Networks. Solve Load Flow. Build Accuracy.",
        "weightage": "13 \u2013 15 Marks",
        "overview_note": "Power Systems is the most extensive subject. "
                         "Focus on per-unit system, fault analysis, load flow, stability, and protection.",
        "groups": [
            ("Power System Fundamentals", [
                "Power System Components","Per-Unit System",
                "Base Quantities &amp; Change of Base",
                "Modelling of Transmission Lines",
                "Short / Medium / Long Line Models",
                "ABCD Parameters","Ferranti Effect",
            ]),
            ("Load Flow Analysis", [
                "Bus Admittance Matrix (Ybus)",
                "Gauss-Seidel Method",
                "Newton-Raphson Load Flow",
                "Fast Decoupled Load Flow",
                "P-V and P-Q Buses","Slack Bus",
            ]),
            ("Fault Analysis", [
                "Symmetrical Fault (3-Phase)",
                "Symmetrical Components","Sequence Networks",
                "LG, LL, LLG Faults",
                "Fault Current Calculation","Zbus Method",
            ]),
            ("Power System Stability", [
                "Swing Equation","Steady-State Stability",
                "Transient Stability","Equal Area Criterion",
                "Critical Clearing Angle","Power-Angle Curve",
            ]),
            ("Protection &amp; Control", [
                "Overcurrent Relays","Differential Relays",
                "Distance Relays","Circuit Breakers",
                "Current &amp; Voltage Transformers",
                "Generator &amp; Transformer Protection",
                "Automatic Generation Control (AGC)",
                "Economic Load Dispatch",
            ]),
        ],
    },
    {
        "name": "Control Systems",
        "tagline": "Analyze Systems. Design Controllers. Score Consistently.",
        "weightage": "9 \u2013 11 Marks",
        "overview_note": "Control Systems is highly conceptual with numerical questions on stability "
                         "criteria, root locus, and Bode plots. Practice block diagram reduction carefully.",
        "groups": [
            ("Modelling &amp; Block Diagrams", [
                "Transfer Functions","Block Diagram Reduction",
                "Signal Flow Graphs","Mason&#x2019;s Gain Formula",
                "Modelling of Mechanical Systems",
                "Modelling of Electrical Systems",
            ]),
            ("Time Domain Analysis", [
                "First &amp; Second Order Systems",
                "Transient Response Parameters",
                "Steady-State Error",
                "Error Constants (Kp, Kv, Ka)","Types of Systems",
                "Unit Step / Ramp / Parabolic Response",
            ]),
            ("Stability Analysis", [
                "Routh-Hurwitz Criterion","BIBO Stability",
                "Characteristic Equation",
                "Marginally Stable Systems",
                "Effect of Gain on Stability",
            ]),
            ("Root Locus", [
                "Root Locus Construction Rules",
                "Angle &amp; Magnitude Condition",
                "Centroid &amp; Asymptotes","Breakaway Points",
                "Effect of Adding Poles/Zeros",
            ]),
            ("Frequency Domain Analysis", [
                "Bode Plots","Gain Margin &amp; Phase Margin",
                "Nyquist Criterion","Nyquist Plot",
                "Polar Plots","Gain &amp; Phase Crossover Frequencies",
                "M &amp; N Circles",
            ]),
            ("Controllers &amp; State Space", [
                "P / PI / PD / PID Controllers",
                "Lead &amp; Lag Compensators",
                "Lead-Lag Compensator",
                "State Space Representation",
                "Controllability &amp; Observability",
                "State Feedback &amp; Pole Placement",
            ]),
        ],
    },
    {
        "name": "Power Electronics",
        "tagline": "Master Converters. Understand Switching. Improve Accuracy.",
        "weightage": "7 \u2013 9 Marks",
        "overview_note": "Power Electronics requires understanding converter topologies and waveform "
                         "analysis. Focus on rectifiers, inverters, choppers, and firing angle calculations.",
        "groups": [
            ("Power Semiconductor Devices", [
                "Diode Characteristics","SCR (Thyristor) Characteristics",
                "MOSFET &amp; IGBT","GTO",
                "Turn-on &amp; Turn-off Mechanisms",
                "Gate Drive Requirements",
            ]),
            ("Rectifiers", [
                "Half-Wave &amp; Full-Wave Rectifiers",
                "Single-Phase Half-Controlled Rectifier",
                "Single-Phase Fully-Controlled Rectifier",
                "Three-Phase Rectifiers",
                "Ripple Factor &amp; Form Factor",
                "Effect of Source Inductance",
            ]),
            ("DC-DC Converters (Choppers)", [
                "Step-Down (Buck) Converter",
                "Step-Up (Boost) Converter",
                "Buck-Boost Converter","Cuk Converter",
                "Continuous &amp; Discontinuous Mode",
                "Duty Cycle &amp; Voltage Gain",
            ]),
            ("Inverters", [
                "Single-Phase Half-Bridge Inverter",
                "Single-Phase Full-Bridge Inverter",
                "Three-Phase Inverter (120 &amp; 180 Mode)",
                "PWM Techniques",
                "Total Harmonic Distortion (THD)",
            ]),
            ("AC-AC Converters &amp; Drives", [
                "AC Voltage Controllers","Cycloconverters",
                "DC Motor Drives","AC Motor Drives (VFD)",
            ]),
        ],
    },
    {
        "name": "Analog &amp; Digital Electronics",
        "tagline": "Build Circuit Intuition. Improve Analysis. Score More.",
        "weightage": "8 \u2013 10 Marks",
        "overview_note": "Covers amplifiers, op-amp circuits, and digital logic. "
                         "Focus on BJT/MOSFET biasing, op-amp applications, and combinational/sequential circuits.",
        "groups": [
            ("Diode &amp; Special Circuits", [
                "Diode Characteristics &amp; Models",
                "Clipper &amp; Clamper Circuits",
                "Zener Diode Applications",
                "Special Diodes (Schottky, Tunnel, LED)",
            ]),
            ("BJT &amp; MOSFET Amplifiers", [
                "BJT Biasing &amp; DC Operating Point",
                "Small-Signal Model of BJT",
                "CE, CB, CC Configurations",
                "MOSFET Structure &amp; Characteristics",
                "MOSFET Biasing","Small-Signal Model of MOSFET",
                "CS, CG, CD Configurations",
                "Frequency Response of Amplifiers",
            ]),
            ("Op-Amp Circuits", [
                "Ideal Op-Amp Characteristics",
                "Inverting &amp; Non-Inverting Amplifiers",
                "Summing &amp; Difference Amplifiers",
                "Integrator &amp; Differentiator",
                "Comparators &amp; Schmitt Trigger",
                "Oscillators (Wien Bridge, Phase Shift)",
                "Active Filters (LP, HP, BP)",
            ]),
            ("Digital Logic", [
                "Number Systems &amp; Codes",
                "Boolean Algebra &amp; Logic Gates",
                "K-Map Minimization",
                "Combinational Circuits (Adder, MUX, Decoder)",
                "Flip-Flops (SR, D, JK, T)",
                "Registers &amp; Counters",
                "Synchronous &amp; Asynchronous Design",
            ]),
            ("A/D &amp; D/A Converters", [
                "DAC Circuits (R-2R Ladder, Weighted Resistor)",
                "ADC Circuits (Flash, SAR, Sigma-Delta)",
                "Resolution &amp; Accuracy",
                "Sampling &amp; Quantization",
            ]),
        ],
    },
    {
        "name": "Measurements &amp; Instrumentation",
        "tagline": "Understand Measurement Principles. Improve Accuracy. Score Consistently.",
        "weightage": "5 \u2013 7 Marks",
        "overview_note": "Focus on bridge circuits (Wheatstone, Maxwell, Schering), "
                         "measuring instruments, transducers, and error analysis.",
        "groups": [
            ("Measuring Instruments", [
                "PMMC Instrument","Moving Iron Instrument",
                "Electrodynamometer","Induction Type Instruments",
                "Extension of Range (Shunt &amp; Multiplier)",
                "Loading Effect &amp; Input Impedance",
            ]),
            ("Bridge Circuits", [
                "Wheatstone Bridge","Kelvin&#x2019;s Double Bridge",
                "Maxwell&#x2019;s Bridge","Hay&#x2019;s Bridge",
                "Schering Bridge","Anderson&#x2019;s Bridge",
            ]),
            ("Power &amp; Energy Measurement", [
                "Single-Phase Wattmeter",
                "Three-Phase Power Measurement",
                "Two-Wattmeter Method",
                "Energy Meter","Power Factor Meters",
            ]),
            ("Transducers &amp; Signal Conditioning", [
                "Resistive Transducers (RTD, Thermistor)",
                "Inductive Transducers (LVDT)",
                "Capacitive Transducers",
                "Piezoelectric Transducers","Strain Gauge",
                "Op-Amp in Instrumentation",
            ]),
            ("Electronic Instruments &amp; Errors", [
                "CRO (Cathode Ray Oscilloscope)",
                "Digital Voltmeter","Frequency Counter","Q-Meter",
                "Errors in Measurement",
                "Gross / Systematic / Random Errors",
                "Statistical Analysis","Calibration",
            ]),
        ],
    },
    {
        "name": "General Aptitude",
        "tagline": "Improve Speed. Strengthen Accuracy. Maximize Scoring Potential.",
        "weightage": "15 Marks (Fixed)",
        "overview_note": "General Aptitude carries 15 fixed marks. "
                         "High accuracy here directly improves your final score and AIR.",
        "groups": [
            ("Verbal Ability", [
                "Grammar","Vocabulary","Sentence Completion",
                "Reading Comprehension","Word Analogy","Critical Reasoning",
            ]),
            ("Quantitative Aptitude", [
                "Percentages","Profit &amp; Loss","Ratio &amp; Proportion",
                "Time &amp; Work","Time, Speed &amp; Distance",
                "Simple &amp; Compound Interest",
                "Number System","Averages",
            ]),
            ("Logical Reasoning", [
                "Puzzles","Blood Relations","Direction Sense",
                "Coding-Decoding","Series Completion",
                "Logical Deductions","Syllogisms",
            ]),
            ("Data Interpretation", [
                "Bar Charts","Line Graphs","Pie Charts","Tables","Mixed DI",
            ]),
        ],
    },
]
for subj_idx, subj in enumerate(SUBJECTS):
    story.extend(subject_divider(
        subj["name"], subj["tagline"], subj["weightage"],
        subj.get("overview_note",""), []
    ))

    # Topic Tracker Groups — omit Topic Notes on the very last group
    # to prevent a near-empty page with just "Topic Notes:" on it
    _groups = subj["groups"]
    for _gi, (grp_name, subtopics) in enumerate(_groups):
        story.append(P(grp_name, H4))
        story.append(tracker_table(subtopics))
        story.append(SP(4))
        _is_last_group = (_gi == len(_groups) - 1)
        if not _is_last_group:
            story.append(notes_block("Topic Notes:", LABEL, 2, extra_space=8))

    # Ensure next subject starts on a fresh page (skip on last subject — Section 3 divider provides it)
    if subj_idx < len(SUBJECTS) - 1:
        story.append(PageBreak())


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — FORMULA MASTERY LOG
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("2", "Formula Mastery Log",
    "Write. Recall. Verify.\nEvery Formula. Every Subject.\nMastery before the Exam."))

story.append(set_section("Formula Mastery Log"))
story.append(P(
    "GATE EE is formula-intensive. This section gives every EE subject its own Formula Log and "
    "Derivation Tracker. The key rule: <b>write each formula yourself</b> \u2014 do not just read it. "
    "Active writing builds recall far more effectively than passive review. "
    "After each revision cycle, tick the recall check. Flag any formula that trips you up in mocks "
    "and return to it before the next test.", BODYJ))
story.append(SP(6))
story.append(P(
    "How to use this section:  (1) After finishing a topic, write the formula in the Formula column. "
    "(2) Write the condition or context in which it applies. "
    "(3) After each revision cycle, do a blank-paper recall test \u2014 tick the Rev column only if you "
    "recalled it correctly without looking. "
    "(4) Flag difficult formulas and add them to the Weak Formula List at the end of each subject.", SMALL))
story.append(SP(8))
story.append(HR())
story.append(PageBreak())

# ── Per-subject formula data ────────────────────────────────────────────────
FORMULA_SUBJECTS = [
    {
        "name": "Engineering Mathematics",
        "formulas": [
            ("Eigenvalue equation",                    "det(A \u2212 \u03bbI) = 0",                          "Finding eigenvalues of matrix A"),
            ("Cayley-Hamilton Theorem",                "A satisfies its own characteristic equation",      "Matrix polynomial identity"),
            ("Euler\u2019s formula",                       "e^{j\u03b8} = cos\u03b8 + j sin\u03b8",                    "Complex exponential \u2014 used in phasor analysis"),
            ("Cauchy-Riemann Equations",               "\u2202u/\u2202x = \u2202v/\u2202y;  \u2202u/\u2202y = \u2212\u2202v/\u2202x", "Analytic function condition"),
            ("Residue Theorem",                        "\u222e f(z)dz = 2\u03c0j \u03a3 Res(f, z_k)",              "Contour integration around poles"),
            ("Bayes\u2019 Theorem",                         "P(A|B) = P(B|A)\u00b7P(A) / P(B)",               "Conditional probability"),
            ("Normal distribution PDF",                "f(x) = (1/\u03c3\u221a2\u03c0) e^{\u2212(x\u2212\u03bc)\u00b2/2\u03c3\u00b2}","Gaussian distribution"),
            ("Trapezoidal rule",                       "\u222bf dx \u2248 h/2 [f\u2080 + 2f\u2081+\u2026+2f_{n-1} + f_n]","Numerical integration"),
            ("Newton-Raphson iteration",               "x_{n+1} = x_n \u2212 f(x_n)/f\u2019(x_n)",           "Root finding"),
            ("Taylor series",                          "f(x) = \u03a3 f^(n)(a)/n! \u00b7 (x\u2212a)^n",      "Function approximation around point a"),
            ("Green\u2019s Theorem",                        "\u222e(P dx+Q dy) = \u222c(\u2202Q/\u2202x\u2212\u2202P/\u2202y)dA","Line integral \u2192 area integral"),
            ("Divergence Theorem",                     "\u222c\u222c F\u00b7dS = \u222b\u222b\u222b (\u2207\u00b7F) dV","Surface integral \u2192 volume integral"),
        ],
        "derivations": [
            ("Derivation of Eigenvalue Equation",      "det(A \u2212 \u03bbI) = 0 from Av = \u03bbv"),
            ("Cauchy-Riemann from differentiability",  "Complex differentiability \u21d2 CR equations"),
            ("Residue from Laurent series",            "Res = coefficient of (z\u2212z_0)^{-1}"),
        ],
    },
    {
        "name": "Electric Circuits",
        "formulas": [
            ("Ohm\u2019s Law",                              "V = IR",                                         "Linear resistor; V in volts, I in amps, R in ohms"),
            ("KVL",                                    "\u03a3V = 0 (around any closed loop)",               "Sum of voltage drops = 0 in any loop"),
            ("KCL",                                    "\u03a3I = 0 (at any node)",                          "Sum of currents at a node = 0"),
            ("Thevenin Voltage",                       "V_th = V_{oc}",                                  "Open-circuit voltage at terminals"),
            ("Thevenin Resistance",                    "R_th = V_{oc} / I_{sc}",                         "Or: deactivate sources, find R_eq"),
            ("Maximum Power Transfer",                 "R_L = R_th  \u21d2  P_max = V_th\u00b2 / 4R_th",   "Load = source impedance for max power"),
            ("Impedance (series RLC)",                 "Z = R + j(\u03c9L \u2212 1/\u03c9C)",              "AC impedance; \u03c9 = 2\u03c0f"),
            ("Resonant frequency",                     "\u03c9_0 = 1/\u221a(LC)  \u21d2  f_0 = 1/(2\u03c0\u221a(LC))","Series/parallel resonance condition"),
            ("Quality factor Q",                       "Q = \u03c9_0 L / R = 1/(\u03c9_0 CR)",             "Sharpness of resonance"),
            ("3-phase power (balanced)",               "P = \u221a3 V_L I_L cos\u03c6",                   "Line quantities; \u03c6 = power factor angle"),
            ("RC time constant",                       "\u03c4 = RC",                                       "Time for voltage to reach 63.2% of final"),
            ("RL time constant",                       "\u03c4 = L/R",                                      "Time for current to reach 63.2% of final"),
            ("Energy in capacitor",                    "W = \u00bdCV\u00b2",                               "Stored electrostatic energy"),
            ("Energy in inductor",                     "W = \u00bdLI\u00b2",                               "Stored magnetic energy"),
            ("Two-port Z-parameters",                  "V_1=Z_{11}I_1+Z_{12}I_2; V_2=Z_{21}I_1+Z_{22}I_2","Open-circuit impedance parameters"),
        ],
        "derivations": [
            ("Thevenin\u2019s Theorem proof",              "Replace network by V_th in series with R_th"),
            ("Maximum Power Transfer derivation",      "dP_L/dR_L = 0 \u21d2 R_L = R_th"),
            ("Series RLC transient response",          "Characteristic equation: Ls\u00b2 + Rs + 1/C = 0"),
            ("Star-Delta transformation",              "\u0394\u2194Y conversion formulas derivation"),
        ],
    },
    {
        "name": "Electromagnetic Fields",
        "formulas": [
            ("Coulomb\u2019s Law",                          "F = kq_1q_2/r\u00b2  (k=1/4\u03c0\u03b5\u2080)",   "Force between point charges"),
            ("Gauss\u2019s Law (integral)",                 "\u222e D\u00b7dS = Q_{enc}",                       "Total flux = enclosed charge"),
            ("Electric field from potential",          "E = \u2212\u2207V",                                 "E points in direction of decreasing V"),
            ("Poisson\u2019s Equation",                     "\u2207\u00b2V = \u2212\u03c1/\u03b5",            "With charge distribution \u03c1"),
            ("Laplace\u2019s Equation",                     "\u2207\u00b2V = 0",                             "In charge-free region"),
            ("Biot-Savart Law",                        "dH = I dl \u00d7 a_R / 4\u03c0R\u00b2",            "Magnetic field from current element"),
            ("Ampere\u2019s Law",                           "\u222e H\u00b7dl = I_{enc}",                     "For symmetric current distributions"),
            ("Faraday\u2019s Law",                          "emf = \u2212d\u03a6/dt = \u2212d/dt \u222c B\u00b7dS","Induced emf from changing flux"),
            ("Maxwell\u2019s 1st (Gauss E)",               "\u2207\u00b7D = \u03c1_v",                      "Differential form"),
            ("Maxwell\u2019s 2nd (Gauss B)",               "\u2207\u00b7B = 0",                             "No magnetic monopoles"),
            ("Maxwell\u2019s 3rd (Faraday)",               "\u2207\u00d7E = \u2212\u2202B/\u2202t",         "Differential form of Faraday"),
            ("Maxwell\u2019s 4th (Ampere-Maxwell)",        "\u2207\u00d7H = J + \u2202D/\u2202t",          "Displacement current included"),
            ("Poynting Vector",                        "S = E \u00d7 H  (W/m\u00b2)",                     "Power flow density in EM field"),
            ("Wave equation (free space)",             "\u2207\u00b2E = \u03bc\u2080\u03b5\u2080 \u2202\u00b2E/\u2202t\u00b2","Speed of light c = 1/\u221a(\u03bc\u2080\u03b5\u2080)"),
        ],
        "derivations": [
            ("Maxwell\u2019s 4th equation derivation",     "Add displacement current \u2202D/\u2202t to Ampere\u2019s Law"),
            ("Wave equation from Maxwell\u2019s eqs",     "Take curl of Faraday, substitute Ampere"),
            ("Boundary conditions derivation",         "Apply integral forms across an interface"),
        ],
    },
    {
        "name": "Signals & Systems",
        "formulas": [
            ("Continuous convolution",                 "y(t) = x(t) * h(t) = \u222b x(\u03c4)h(t\u2212\u03c4)d\u03c4","Output of LTI system"),
            ("Discrete convolution",                   "y[n] = x[n]*h[n] = \u03a3 x[k]h[n\u2212k]",       "Discrete LTI system output"),
            ("CTFT pair",                              "X(j\u03c9) = \u222b x(t)e^{\u2212j\u03c9t}dt",     "Continuous-time Fourier Transform"),
            ("CTFT inverse",                           "x(t) = (1/2\u03c0)\u222b X(j\u03c9)e^{j\u03c9t}d\u03c9","Inverse CTFT"),
            ("Fourier series coefficients",            "c_n = (1/T)\u222b x(t)e^{\u2212jn\u03c9_0 t}dt",  "Periodic signal; \u03c9_0 = 2\u03c0/T"),
            ("Parseval\u2019s Theorem (CT)",               "\u222b|x(t)|\u00b2dt = (1/2\u03c0)\u222b|X(j\u03c9)|\u00b2d\u03c9","Energy in time = energy in frequency"),
            ("Sampling Theorem",                       "f_s \u2265 2f_{max}  (Nyquist rate)",              "No aliasing if sampled above Nyquist"),
            ("Unilateral Laplace Transform",           "X(s) = \u222b\u2080\u221e x(t)e^{\u2212st}dt",    "s = \u03c3 + j\u03c9; ROC must be specified"),
            ("Final Value Theorem",                    "lim_{t\u2192\u221e} x(t) = lim_{s\u21920} sX(s)","Valid only if poles in left-half s-plane"),
            ("Initial Value Theorem",                  "lim_{t\u21920+} x(t) = lim_{s\u2192\u221e} sX(s)","For causal signals"),
            ("Z-Transform",                            "X(z) = \u03a3_{n=-\u221e}^{\u221e} x[n]z^{\u2212n}","Discrete-time frequency analysis"),
            ("Z-Transform final value",                "lim_{n\u2192\u221e} x[n] = lim_{z\u21921}(z\u22121)X(z)","Poles inside unit circle for stability"),
            ("Transfer function",                      "H(s) = Y(s)/X(s) = L{h(t)}",               "Ratio of output to input Laplace transforms"),
            ("BIBO stability condition",               "Poles of H(s) strictly in left-half plane",  "All real parts of poles < 0"),
        ],
        "derivations": [
            ("Convolution from superposition",        "LTI response to \u03b4(t-\u03c4) \u21d2 h(t-\u03c4); integrate"),
            ("Sampling theorem derivation",           "Spectrum of sampled signal; aliasing when f_s < 2B"),
            ("Final Value Theorem derivation",        "Apply limit s\u21920 to sX(s) using integration by parts"),
        ],
    },
    {
        "name": "Electrical Machines",
        "formulas": [
            ("Transformer EMF equation",              "E = 4.44 f N \u03a6_m",                           "f=frequency, N=turns, \u03a6_m=max flux"),
            ("Transformer voltage ratio",             "V_1/V_2 = N_1/N_2 = a  (turns ratio)",         "Ideal transformer; a = turns ratio"),
            ("Transformer current ratio",             "I_1/I_2 = N_2/N_1 = 1/a",                     "Ideal transformer"),
            ("Transformer voltage regulation",        "VR% = (V_{NL}\u2212V_{FL})/V_{FL} \u00d7 100",  "NL=no load, FL=full load"),
            ("Transformer efficiency",                "\u03b7 = P_{out}/(P_{out}+P_{fe}+P_{cu})",     "P_fe=core loss, P_cu=copper loss"),
            ("DC machine EMF equation",               "E = P\u03a6NZ / (60A)",                        "P=poles, Z=conductors, A=parallel paths"),
            ("DC motor torque",                       "T = P\u03a6ZI_a / (2\u03c0A)",                 "I_a=armature current"),
            ("Induction motor slip",                  "s = (N_s\u2212N_r)/N_s",                       "N_s=synchronous speed, N_r=rotor speed"),
            ("Induction motor synchronous speed",     "N_s = 120f/P  (rpm)",                          "f=supply freq, P=number of poles"),
            ("IM torque equation",                    "T = (3/\u03c9_s) \u00b7 sE_2\u00b2R_2/((R_2)\u00b2+(sX_2)\u00b2)","At slip s; \u03c9_s=synchronous angular speed"),
            ("IM max torque slip",                    "s_m = R_2/X_2",                               "Slip at which maximum torque occurs"),
            ("Synchronous generator EMF",             "E_f = V_t + I_a(R_a + jX_s)",                 "Per-phase equivalent circuit"),
            ("Synchronous generator power",           "P = (E_f V_t / X_s) sin\u03b4",               "\u03b4=load angle (power angle)"),
            ("Synchronous motor V-curve",             "I_a vs I_f at constant load",                 "Unity PF at minimum I_a"),
        ],
        "derivations": [
            ("Transformer EMF derivation",            "e = N d\u03a6/dt; \u03a6=\u03a6_m sin\u03c9t \u21d2 E=4.44fN\u03a6_m"),
            ("IM torque-slip derivation",             "Power across air gap; differentiate for max torque"),
            ("Synchronous machine power equation",    "P = E_f V_t sin\u03b4 / X_s from phasor diagram"),
            ("Two-reaction theory (salient pole)",    "d-q axis decomposition; P = [V_t E_f sin\u03b4/X_d] + [V_t\u00b2(X_d\u2212X_q)sin2\u03b4/2X_dX_q]"),
        ],
    },
    {
        "name": "Power Systems",
        "formulas": [
            ("Per-unit value",                        "X_pu = X_actual / X_base",                    "Normalise to common base"),
            ("Change of base (pu)",                   "X_pu,new = X_pu,old \u00d7 (MVA_new/MVA_old) \u00d7 (kV_old/kV_new)\u00b2","Convert pu impedance to new base"),
            ("Transmission line ABCD",                "[V_S; I_S] = [A B; C D][V_R; I_R]",          "A=D for symmetric line; AD\u2212BC=1"),
            ("Short line model",                      "V_S = V_R + I_R Z;  A=1, B=Z, C=0, D=1",    "Series impedance only; no shunt"),
            ("Medium line (\u03c0 model)",                "A=1+ZY/2; B=Z; C=Y(1+ZY/4); D=A",        "Z=series, Y=shunt admittance"),
            ("Ferranti effect voltage rise",          "V_S < V_R on lightly loaded long line",       "Due to line capacitance charging"),
            ("Fault MVA (3-phase)",                   "S_fault = V_{pu}/(Z_f + Z_s) \u00b7 MVA_base","Thevenin equivalent at fault point"),
            ("Sequence network (LG fault)",           "I_a1 = V_f/(Z_1+Z_2+Z_0+3Z_f)",             "Z_1,Z_2,Z_0=sequence impedances"),
            ("Swing equation",                        "M d\u00b2\u03b4/dt\u00b2 = P_m \u2212 P_e",   "M=inertia; P_m=mech, P_e=elect power"),
            ("Equal area criterion",                  "A_{acc} = A_{dec} for critical stability",   "Area under P-\u03b4 curve"),
            ("Critical clearing angle",               "cos\u03b4_cr = [(P_m/P_{max,post})(\u03c0\u2212\u03b4_0\u2212\u03b4_{cr,post})+cos\u03b4_{cr,post}]","From equal area criterion"),
            ("Economic dispatch (\u03bb condition)",       "dC_i/dP_i = \u03bb for all i",              "\u03bb=incremental cost; same for all units"),
            ("Power flow equation",                   "P_i = \u03a3|V_i||V_j||Y_{ij}|cos(\u03b8_{ij}+\u03b4_j\u2212\u03b4_i)","For bus i in load flow"),
        ],
        "derivations": [
            ("Swing equation derivation",             "Net torque = J d\u03c9/dt; convert to electrical degrees"),
            ("Equal area criterion from swing eq",    "Multiply both sides by d\u03b4/dt; integrate; stability = equal areas"),
            ("Symmetrical component transformation",  "[a] = [1,1,1;1,a,a\u00b2;1,a\u00b2,a]/3; [I_{012}]=[a][I_{abc}]"),
            ("Ybus formation",                        "Y_{ii}=sum of admittances at bus i; Y_{ij}=\u2212y_{ij}"),
        ],
    },
    {
        "name": "Control Systems",
        "formulas": [
            ("Standard 2nd-order TF",                 "G(s) = \u03c9_n\u00b2 / (s\u00b2 + 2\u03b6\u03c9_n s + \u03c9_n\u00b2)","Natural freq \u03c9_n, damping ratio \u03b6"),
            ("Damped natural frequency",              "\u03c9_d = \u03c9_n\u221a(1\u2212\u03b6\u00b2)",  "Frequency of damped oscillation"),
            ("Peak overshoot",                        "M_p = e^{\u2212\u03c0\u03b6/\u221a(1\u2212\u03b6\u00b2)} \u00d7 100%","For underdamped 2nd-order system"),
            ("Settling time (2%)",                    "t_s \u2248 4/(\u03b6\u03c9_n)",               "Time to stay within \u00b12% of final value"),
            ("Rise time",                             "t_r = (\u03c0\u2212\u03b2)/\u03c9_d  where \u03b2=cos\u207b\u00b9\u03b6","10% to 90% of final value"),
            ("Steady-state error (unity feedback)",   "e_{ss} = 1/(1+K_p) for step input",          "K_p=position error constant"),
            ("Routh-Hurwitz",                         "All elements in first column > 0",            "Necessary & sufficient for stability"),
            ("Root locus angle condition",            "\u2220G(s)H(s) = (2k+1)\u00d7180\u00b0",     "Points on root locus satisfy this"),
            ("Root locus magnitude condition",        "|G(s)H(s)| = 1",                             "Closed-loop poles satisfy both conditions"),
            ("Centroid of asymptotes",                "\u03c3_a = (\u03a3poles \u2212 \u03a3zeros)/(n\u2212m)","n=poles, m=zeros"),
            ("Gain margin",                           "GM = 1/|G(j\u03c9_{pc})|  in dB: 20 log(GM)","At phase crossover frequency \u03c9_{pc}"),
            ("Phase margin",                          "PM = 180\u00b0 + \u2220G(j\u03c9_{gc})",      "At gain crossover frequency \u03c9_{gc}"),
            ("Lead compensator",                      "G_c(s) = K(s+z)/(s+p);  z < p",             "Improves phase margin; speeds up response"),
            ("State equation",                        "\u1e8b = Ax + Bu;  y = Cx + Du",              "State-space representation"),
            ("Controllability matrix",                "C = [B AB A\u00b2B \u2026 A^{n-1}B]",        "System controllable if rank(C) = n"),
        ],
        "derivations": [
            ("Peak overshoot derivation",             "Impulse response of 2nd order; find max; substitute"),
            ("Routh array construction",              "Row by row from characteristic polynomial coefficients"),
            ("Root locus departure angle",            "Angle condition at a complex pole"),
            ("Mason\u2019s gain formula derivation",      "Sum of forward path gains / (1 \u2212 loop gains + ...)"),
        ],
    },
    {
        "name": "Power Electronics",
        "formulas": [
            ("Average output (half-wave rect.)",      "V_{dc} = V_m / \u03c0",                       "V_m = peak voltage; resistive load"),
            ("Average output (full-wave rect.)",      "V_{dc} = 2V_m / \u03c0",                      "Both half cycles; resistive load"),
            ("Average output (controlled rect., \u03b1)","V_{dc} = (2V_m / \u03c0) cos\u03b1",       "\u03b1 = firing angle of SCR"),
            ("Ripple factor",                         "RF = \u221a[(V_{rms}/V_{dc})\u00b2 \u2212 1]","Measure of AC ripple"),
            ("Buck converter output",                 "V_o = D \u00b7 V_s",                          "D = duty cycle (0 to 1)"),
            ("Boost converter output",                "V_o = V_s / (1\u2212D)",                      "Output always > input"),
            ("Buck-boost output",                     "V_o = \u2212D V_s / (1\u2212D)",              "Inverts polarity"),
            ("Inductor current ripple (buck)",        "\u0394I_L = V_s D(1\u2212D) / (f_s L)",       "f_s = switching frequency"),
            ("THD definition",                        "THD = \u221a(\u03a3V_n\u00b2) / V_1",          "V_1 = fundamental RMS; V_n = harmonic n"),
            ("SCR latching current",                  "I_G required until I_A > I_{latch}",          "Must exceed latching current to latch on"),
            ("Chopper average voltage",               "V_o = \u03b3 V_s  where \u03b3 = T_{on}/T",   "\u03b3 = duty cycle"),
            ("3-phase fully controlled avg output",   "V_{dc} = (3\u221a3 V_m / \u03c0) cos\u03b1",  "For 3-phase bridge rectifier"),
        ],
        "derivations": [
            ("Buck converter voltage derivation",     "Volt-second balance on inductor: V_s D T = V_o(1-D)T"),
            ("Boost converter voltage derivation",    "Volt-second balance: V_s DT = (V_o-V_s)(1-D)T"),
            ("Ripple factor derivation",              "V_{rms}\u00b2 = V_{dc}\u00b2 + V_{ac,rms}\u00b2; RF = V_{ac}/V_{dc}"),
        ],
    },
    {
        "name": "Analog & Digital Electronics",
        "formulas": [
            ("BJT small-signal g_m",                  "g_m = I_C / V_T  (V_T \u2248 26 mV at 300K)",   "Transconductance at Q-point"),
            ("BJT r_\u03c0",                              "r_\u03c0 = \u03b2 / g_m",                     "Input resistance in small-signal model"),
            ("CE amplifier voltage gain",             "A_v = \u2212g_m R_C  (approx.)",               "With bypass capacitor on emitter"),
            ("MOSFET drain current (saturation)",     "I_D = (k_n/2)(V_{GS}\u2212V_{th})\u00b2",     "k_n = \u03bc_n C_{ox} W/L"),
            ("Op-amp inverting gain",                 "A_v = \u2212R_f / R_1",                        "Virtual ground at \u2212 input"),
            ("Op-amp non-inverting gain",             "A_v = 1 + R_f/R_1",                          "Input at + terminal"),
            ("Op-amp integrator output",              "V_o = \u2212(1/RC) \u222b V_{in} dt",           "R at input, C in feedback"),
            ("Op-amp differentiator output",          "V_o = \u2212RC dV_{in}/dt",                    "C at input, R in feedback"),
            ("Schmitt trigger thresholds",            "V_H = V_{sat} R_1/(R_1+R_2);  V_L = \u2212V_H","Hysteresis window"),
            ("Wien bridge oscillation frequency",     "f = 1/(2\u03c0RC)",                            "Condition: R_f = 2R for oscillation"),
            ("Boolean De Morgan 1",                   "(A+B)\u2019 = A\u2019B\u2019",                 "NOR = AND of complements"),
            ("Boolean De Morgan 2",                   "(AB)\u2019 = A\u2019+B\u2019",                 "NAND = OR of complements"),
            ("DAC resolution (n-bit)",                "\u0394V = V_{FS} / (2^n \u2212 1)",             "V_FS = full-scale voltage"),
            ("Flash ADC comparators",                 "Number = 2^n \u2212 1  comparators for n bits","Most hardware-intensive ADC"),
        ],
        "derivations": [
            ("BJT g_m derivation",                    "I_C = I_S e^{V_{BE}/V_T}; \u2202I_C/\u2202V_{BE} = g_m"),
            ("Op-amp virtual ground proof",           "Infinite gain \u21d2 V+ = V\u2212 \u21d2 virtual short"),
            ("MOSFET I-V in saturation",              "From channel pinch-off; I_D independent of V_{DS}"),
        ],
    },
    {
        "name": "Measurements & Instrumentation",
        "formulas": [
            ("Wheatstone bridge balance",             "P/Q = R/S  (or PS = QR)",                    "No current through galvanometer"),
            ("Kelvin bridge (low resistance)",        "R_x = (P/Q) R_s  (with ratio arms equal)",   "Eliminates lead/contact resistance"),
            ("Maxwell bridge (inductance)",           "L_x = R_2 R_3 C_1;  R_x = R_2 R_3 / R_1",  "Balance conditions"),
            ("Schering bridge (capacitance)",         "C_x = C_1 R_4/R_3;  R_x = R_3 C_4/C_1",    "Balance conditions for lossy cap"),
            ("PMMC deflection",                       "\u03b8 = BANI / k",                            "B=flux, A=area, N=turns, k=spring const"),
            ("Shunt multiplier (ammeter)",            "R_{sh} = I_g R_m / (I\u2212I_g)",            "I_g=FSD current, R_m=meter resistance"),
            ("Series multiplier (voltmeter)",         "R_{se} = V/I_g \u2212 R_m",                  "Extend voltage range"),
            ("Wattmeter power",                       "P = V I \u00b7 cos\u03c6 (single-phase)",     "Power factor angle \u03c6"),
            ("Two-wattmeter method",                  "P = W_1 + W_2;  tan\u03c6 = \u221a3(W_1\u2212W_2)/(W_1+W_2)","3-phase power measurement"),
            ("LVDT output",                           "V_o = K(x)  (linear in displacement x)",     "Differential voltage proportional to displacement"),
            ("Percentage error",                      "% error = (measured\u2212true)/true \u00d7 100","Positive = overread; negative = underread"),
            ("Standard deviation",                    "\u03c3 = \u221a[\u03a3(x_i\u2212\u03bc)\u00b2 / (n\u22121)]","Sample standard deviation"),
        ],
        "derivations": [
            ("Wheatstone bridge balance derivation",  "Apply KVL / KCL; set I_galv = 0 \u21d2 PS = QR"),
            ("Two-wattmeter power factor formula",    "W_1=VI cos(30\u2212\u03c6); W_2=VI cos(30+\u03c6); derive tan\u03c6"),
            ("PMMC deflection torque derivation",     "T_d = BANI; balance with control spring T_c=k\u03b8"),
        ],
    },
]

# ── Build the section pages ─────────────────────────────────────────────────
_FML_NOTE_STY = sty("_fml_note", fontSize=7.5, leading=11, textColor=DGRAY, fontName="LS")

for subj_data in FORMULA_SUBJECTS:
    sname = subj_data["name"]
    story.append(set_section("Formula Mastery Log"))

    # ── Formula log table ──────────────────────────────────────────────────
    story.append(P(f"{sname}  \u2014  Formula Log", H3))
    story.append(HR(thick=0.4))
    story.append(SP(4))
    story.append(P(
        "Write each formula in the Formula column during your first-pass study. "
        "After each revision cycle, test yourself on a blank sheet \u2014 tick only if recalled correctly "
        "without prompting. Flag any formula you got wrong in a mock.", _FML_NOTE_STY))
    story.append(SP(6))

    _CAP_SM = sty(f"_cap_sm_{sname[:4]}", fontSize=7, leading=9, fontName="LS-B",
                  textColor=DGRAY, spaceBefore=0, spaceAfter=0)
    _CAP_SM_C = sty(f"_cap_smc_{sname[:4]}", fontSize=7, leading=9, fontName="LS-B",
                    textColor=DGRAY, spaceBefore=0, spaceAfter=0, alignment=TA_CENTER)
    fm_hdr = [
        Paragraph("#",    _CAP_SM_C),
        Paragraph("Formula Name", _CAP_SM),
        Paragraph("Formula (write it yourself)", _CAP_SM),
        Paragraph("When / Condition to Apply", _CAP_SM),
        Paragraph("R1",   _CAP_SM_C),
        Paragraph("R2",   _CAP_SM_C),
        Paragraph("R3",   _CAP_SM_C),
        Paragraph("Flg",  _CAP_SM_C),
    ]
    fm_rows = [fm_hdr]
    for i, (fname, formula, condition) in enumerate(subj_data["formulas"], 1):
        fm_rows.append([
            Paragraph(str(i), SMALL),
            Paragraph(fname, BODY),
            "",   # blank — student writes the formula
            "",   # blank — student writes the condition
            cbP(CHK, CAP), cbP(CHK, CAP), cbP(CHK, CAP),
            cbP(CHK, CAP),
        ])
    # No extra blank rows — all subjects fit on one page; students add own formulas in the WFL

    # Column widths: #, Name, Formula, Condition, Rev1, Rev2, Rev3, Flag
    fm_cw = [0.28*inch, 1.49*inch, 1.65*inch, 1.55*inch,
             0.33*inch, 0.33*inch, 0.33*inch, 0.29*inch]
    fm_t = Table(fm_rows, colWidths=fm_cw, rowHeights=None)
    fm_t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
        ("LINEBELOW",     (0,0),(-1,0),  0.8,  LGRAY),
        ("LINEBELOW",     (0,1),(-1,-1), 0.5,  LGRAY),
        ("LINEBEFORE",    (0,0),(-1,-1), 0.5,  LGRAY),
        ("LINEAFTER",     (-1,0),(-1,-1),0.5,  LGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 6),
        ("BOTTOMPADDING", (0,0),(-1,-1), 6),
        ("LEFTPADDING",   (0,0),(-1,-1), 4),
        ("ALIGN",         (0,0),(0,-1),  "CENTER"),
        ("ALIGN",         (4,0),(-1,-1), "CENTER"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("FONTNAME",      (0,0),(-1,0),  "LS-B"),
        ("FONTSIZE",      (0,0),(-1,-1), 7.5),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [colors.white, XGRAY]),
    ]))
    story.append(fm_t)

    # ── Weak Formula List — structured recall table (redesigned) ─────────────
    story.append(PageBreak())
    story.append(set_section("Formula Mastery Log"))

    # Title bar
    _WFL_TITLE_STY = sty(f"_wflt_{sname[:4]}", fontSize=9.5, leading=13,
                          fontName="LS-B", textColor=colors.white)
    _wfl_title_t = Table(
        [[Paragraph(
            f'\u26a0  WEAK FORMULA LIST \u2014 {sname.upper()}'
            f'  \u2014  Flag. Write. Recall. Verify.',
            _WFL_TITLE_STY
        )]],
        colWidths=[BODY_W]
    )
    _wfl_title_t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), DGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 7),
        ("BOTTOMPADDING", (0,0),(-1,-1), 7),
        ("LEFTPADDING",   (0,0),(-1,-1), 8),
    ]))
    story.append(_wfl_title_t)

    # Instruction strip
    _WFL_INSTR_STY = sty(f"_wfli_{sname[:4]}", fontSize=7.5, leading=11,
                          fontName="LS", textColor=DGRAY)
    _wfl_instr_t = Table(
        [[Paragraph(
            "\u25b6  When a formula trips you up in a PYQ or mock, log it here immediately. "
            "Write the formula yourself in the Formula column. "
            "Source: <b>P</b> = PYQ &nbsp; <b>M</b> = Mock &nbsp; <b>R</b> = Revision. "
            "Tick R1 / R2 / R3 <i>only</i> when recalled correctly on blank paper \u2014 not just recognised.",
            _WFL_INSTR_STY
        )]],
        colWidths=[BODY_W]
    )
    _wfl_instr_t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), XGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 5),
        ("BOTTOMPADDING", (0,0),(-1,-1), 5),
        ("LEFTPADDING",   (0,0),(-1,-1), 8),
        ("RIGHTPADDING",  (0,0),(-1,-1), 8),
    ]))
    story.append(_wfl_instr_t)
    story.append(SP(4))

    # Column widths: # | Formula Name/Topic | Write the Formula | When It Applies | Src | R1 | R2 | R3
    _COL_NUM  = 0.25 * inch
    _COL_NAME = 1.35 * inch
    _COL_FORM = 2.10 * inch
    _COL_COND = 1.45 * inch
    _COL_SRC  = 0.38 * inch
    _COL_REV  = 0.28 * inch
    _wfl_cws = [_COL_NUM, _COL_NAME, _COL_FORM, _COL_COND,
                _COL_SRC, _COL_REV, _COL_REV, _COL_REV]

    _WFL_CAP  = sty(f"_wflc_{sname[:4]}", fontSize=7, leading=10,
                     fontName="LS-B", textColor=DGRAY, alignment=TA_CENTER)
    _WFL_CAPL = sty(f"_wflcl_{sname[:4]}", fontSize=7, leading=10,
                     fontName="LS-B", textColor=DGRAY)
    _wfl_col_hdr = [
        Paragraph("#",                    _WFL_CAP),
        Paragraph("Formula Name / Topic", _WFL_CAPL),
        Paragraph("Write the Formula",    _WFL_CAPL),
        Paragraph("When It Applies",      _WFL_CAPL),
        Paragraph("Src",                  _WFL_CAP),
        Paragraph("R1",                   _WFL_CAP),
        Paragraph("R2",                   _WFL_CAP),
        Paragraph("R3",                   _WFL_CAP),
    ]

    _N_WFL    = 16
    _wfl_rh   = 28   # pt — room to write a formula with sub/super
    _num_sty  = sty(f"_wfln_{sname[:4]}", fontSize=7, leading=10,
                     fontName="LS", textColor=LGRAY, alignment=TA_CENTER)
    _wfl_data = [_wfl_col_hdr]
    for _ri in range(1, _N_WFL + 1):
        _wfl_data.append([Paragraph(str(_ri), _num_sty), "", "", "", "", "", "", ""])

    _wfl_t = Table(_wfl_data, colWidths=_wfl_cws,
                   rowHeights=[14] + [_wfl_rh] * _N_WFL)
    _wfl_t.setStyle(TableStyle([
        ("BOX",           (0,0),(-1,-1), 0.5, LGRAY),
        ("INNERGRID",     (0,0),(-1,-1), 0.5, LGRAY),
        ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
        ("LINEBELOW",     (0,0),(-1,0),  0.8, LGRAY),
        ("LINEAFTER",     (3,0),(3,-1),  0.8, LGRAY),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [colors.white, colors.HexColor("#FAFAFA")]),
        ("ALIGN",         (0,0),(0,-1),  "CENTER"),
        ("ALIGN",         (4,0),(-1,-1), "CENTER"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1), 2),
        ("BOTTOMPADDING", (0,0),(-1,-1), 2),
        ("LEFTPADDING",   (0,0),(-1,-1), 4),
        ("RIGHTPADDING",  (0,0),(-1,-1), 3),
        ("FONTNAME",      (0,0),(-1,0),  "LS-B"),
        ("FONTSIZE",      (0,0),(-1,-1), 7.5),
    ]))
    story.append(_wfl_t)
    story.append(SP(4))

    # Bottom priority guide
    _WFL_NOTE2_STY = sty(f"_wflnt_{sname[:4]}", fontSize=7, leading=10,
                          fontName="LS", textColor=DGRAY)
    _wfl_bottom = Table(
        [[Paragraph(
            "\u2605  Priority (write 1\u20133 in the margin): "
            "<b>3</b> = failed recall twice or more \u00a0|\u00a0 "
            "<b>2</b> = failed recall once \u00a0|\u00a0 "
            "<b>1</b> = recalled with effort. "
            "Review all Priority-3 rows before every mock.",
            _WFL_NOTE2_STY
        )]],
        colWidths=[BODY_W]
    )
    _wfl_bottom.setStyle(TableStyle([
        ("BOX",           (0,0),(-1,-1), 0.5, LGRAY),
        ("BACKGROUND",    (0,0),(-1,-1), XGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 5),
        ("BOTTOMPADDING", (0,0),(-1,-1), 5),
        ("LEFTPADDING",   (0,0),(-1,-1), 8),
        ("RIGHTPADDING",  (0,0),(-1,-1), 8),
    ]))
    story.append(_wfl_bottom)
    story.append(PageBreak())
    story.append(set_section("Formula Mastery Log"))
    story.append(P(f"{sname}  \u2014  Derivation Tracker", H3))
    story.append(HR(thick=0.4))
    story.append(SP(4))
    story.append(P(
        "Some GATE EE questions test derivation steps, not just the final result. "
        "For each derivation below: write out the key steps from memory. "
        "Tick \u2018Derived\u2019 only when you can reproduce it without looking. "
        "Add your own derivations in the blank rows.", _FML_NOTE_STY))
    story.append(SP(6))

    dv_hdr = [Paragraph(c, CAP) for c in
              ["Derivation", "Starting Point / Key Steps", "Derived?", "Rev 1", "Rev 2", "Rev 3"]]
    dv_rows = [dv_hdr]
    for dname, dsteps in subj_data["derivations"]:
        dv_rows.append([
            Paragraph(dname, BODY),
            "",   # blank — student writes starting point / steps
            cbP(CHK, CAP), cbP(CHK, CAP), cbP(CHK, CAP), cbP(CHK, CAP),
        ])
    # Add 4 blank rows for student's own derivations
    for _ in range(4):
        dv_rows.append(["", "", cbP(CHK, CAP), cbP(CHK, CAP), cbP(CHK, CAP), cbP(CHK, CAP)])

    dv_cw = [1.6*inch, 3.1*inch, 0.5*inch, 0.45*inch, 0.45*inch, 0.45*inch]
    dv_t = Table(dv_rows, colWidths=dv_cw, rowHeights=None)
    dv_t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
        ("LINEBELOW",     (0,0),(-1,0),  0.8,  LGRAY),
        ("LINEBELOW",     (0,1),(-1,-1), 0.5,  LGRAY),
        ("LINEBEFORE",    (0,0),(-1,-1), 0.5,  LGRAY),
        ("LINEAFTER",     (-1,0),(-1,-1),0.5,  LGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 6),
        ("BOTTOMPADDING", (0,0),(-1,-1), 6),
        ("LEFTPADDING",   (0,0),(-1,-1), 4),
        ("ALIGN",         (2,0),(-1,-1), "CENTER"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("FONTNAME",      (0,0),(-1,0),  "LS-B"),
        ("FONTSIZE",      (0,0),(-1,-1), 8),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [colors.white, XGRAY]),
    ]))
    story.append(dv_t)
    story.append(SP(10))
    story.append(notes_block("Derivation Notes  \u2014  (key insights &amp; tricks to remember)", H4, 10))
    story.append(PageBreak())

# ── Master Formula Recall Test page ────────────────────────────────────────
story.append(set_section("Formula Mastery Log"))
story.append(P("Master Formula Recall Test  \u2014  Blank Paper Challenge", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
story.append(P(
    "Use this page before every mock test. Cover all formula logs. On a blank sheet, write every "
    "formula you can recall for each subject below. Then open the formula logs and tick off what you "
    "got right. Anything you missed goes into the Weak Formula List for that subject.", BODYJ))
story.append(SP(8))

recall_hdr = [Paragraph(c, CAP) for c in
              ["Subject", "Formulas Recalled (#)", "Missed (#)", "Accuracy %", "Date", "Action"]]
recall_data = [recall_hdr]
for subj_data in FORMULA_SUBJECTS:
    recall_data.append([Paragraph(subj_data["name"], BODY), "", "", "", "", ""])
recall_cw = [2.1*inch, 0.9*inch, 0.75*inch, 0.75*inch, 0.8*inch, BODY_W-5.3*inch]
recall_t = Table(recall_data, colWidths=recall_cw, rowHeights=None)
recall_t.setStyle(TableStyle([
    ("BACKGROUND",    (0,0),(-1,0),  XGRAY),
    ("LINEBELOW",     (0,0),(-1,0),  0.8,  LGRAY),
    ("LINEBELOW",     (0,1),(-1,-1), 0.5,  LGRAY),
    ("LINEBEFORE",    (0,0),(-1,-1), 0.5,  LGRAY),
    ("LINEAFTER",     (-1,0),(-1,-1),0.5,  LGRAY),
    ("TOPPADDING",    (0,0),(-1,-1), 6),
    ("BOTTOMPADDING", (0,0),(-1,-1), 6),
    ("LEFTPADDING",   (0,0),(-1,-1), 5),
    ("ALIGN",         (1,1),(-2,-1), "CENTER"),
    ("FONTNAME",      (0,0),(-1,0),  "LS-B"),
    ("FONTSIZE",      (0,0),(-1,-1), 8.5),
]))
story.append(recall_t)
story.append(SP(10))
story.append(notes_block("Recurring weak formulas (across all subjects):", H4, 5))

# ── PYQ Tracker is now Section 3 ──────────────────────────────────────────

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — PYQ TRACKER  (Subject-wise redesign)
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("3", "PYQ Tracker",
    "Analyze Subject-wise.\nTrack Every Topic.\nImprove Accuracy."))

# ── Shared style helpers ────────────────────────────────────────────────────
def std_table(rows, cw, row_h=None, hdr_bg=XGRAY):
    rh = row_h if row_h else [None]*len(rows)
    t = Table(rows, colWidths=cw, rowHeights=rh)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),hdr_bg),
        ("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),
        ("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),3),
        ("BOTTOMPADDING",(0,0),(-1,-1),3),
        ("LEFTPADDING",(0,0),(-1,-1),5),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),
        ("FONTSIZE",(0,0),(-1,-1),8.5),
    ]))
    return t

def hdr(cols): return [Paragraph(c, CAP) for c in cols]

_STY_SMLCB = sty("_smlcb", fontSize=7, leading=10)

# ── PAGE 1: Master PYQ Dashboard ───────────────────────────────────────────
story.append(P("Master PYQ Dashboard", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
story.append(P("Subject-wise Summary", H4))

PYQ_SUBJECTS = [
    ("Engineering Mathematics", ["Linear Algebra","Calculus","Differential Equations","Complex Analysis","Probability & Stats","Numerical Methods"]),
    ("Electric Circuits",       ["KVL/KCL & Theorems","Transient Analysis","AC Circuits","Two-Port Networks","Three-Phase Circuits"]),
    ("Electromagnetic Fields",  ["Electrostatics","Magnetostatics","Maxwell Equations","EM Induction","Wave Propagation"]),
    ("Signals & Systems",       ["Signal Classification","LTI Systems","Fourier Analysis","Laplace Transform","Z-Transform"]),
    ("Electrical Machines",     ["Transformers","DC Machines","Induction Motors","Synchronous Machines","Single-Phase Motors"]),
    ("Power Systems",           ["Per-Unit System","Load Flow","Fault Analysis","Stability","Protection & Control"]),
    ("Control Systems",         ["Block Diagrams","Time Domain Analysis","Stability","Root Locus","Frequency Domain"]),
    ("Power Electronics",       ["Semiconductor Devices","Rectifiers","Choppers (DC-DC)","Inverters","AC-AC Converters"]),
    ("Analog & Digital Elec.",  ["Diode Circuits","BJT & MOSFET","Op-Amp Circuits","Digital Logic","ADC/DAC"]),
    ("Measurements & Instr.",   ["Measuring Instruments","Bridge Circuits","Power Measurement","Transducers","Error Analysis"]),
    ("General Aptitude",        ["Grammar","Reading Comprehension","Quantitative Aptitude","Logical Reasoning","Data Interpretation"]),
]

dash_hdr = hdr(["Subject","Total Qs","Attempted","Correct","Accuracy %","Marks Lost","Done"])
dash_rows = [dash_hdr] + [
    [Paragraph(s[0], BODY),"","","","","",cbP(CHK, BODY)]
    for s in PYQ_SUBJECTS
]
# Column widths scaled to fit BODY_W=450pt (8×11)
dash_cw = [1.9*inch,0.6*inch,0.75*inch,0.6*inch,0.75*inch,0.75*inch,0.65*inch]
story.append(std_table(dash_rows, dash_cw))
story.append(SP(10))

# Year × Subject matrix
story.append(P("Year-wise Accuracy Matrix  (fill in accuracy % per subject per year)", H4))
YEARS = ["2025","2024","2023","2022","2021","2020","2019","2018"]
SHORT = ["E.Math","Elec.C","EMF","S&S","E.Mach","Pwr.S","Ctrl","Pwr.E","Ana.D","M&I","GA"]
ym_hdr = hdr(["Year"] + SHORT)
ym_rows = [ym_hdr] + [[Paragraph(y,BODY)] + [""]*11 for y in YEARS]
ym_cw  = [0.55*inch] + [(BODY_W-0.55*inch)/11]*11
ym_t = std_table(ym_rows, ym_cw)
ym_t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),
    ("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),
    ("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),
    ("FONTSIZE",(0,0),(-1,-1),7),
    ("LEFTPADDING",(0,0),(-1,-1),2),
    ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ("ALIGN",(1,0),(-1,-1),"CENTER"),
]))
story.append(ym_t)
story.append(PageBreak())

# ── PAGES 3–24: 11 subjects × 2 pages each ─────────────────────────────────

_STY_SESSION_HDR = sty("_session_hdr", fontSize=9, fontName="LS-B", leading=13)

def pyq_subject_spread(subj_name, topics):
    """Two pages per subject: topic log (p1) + session sheets (p2)."""
    pages = []

    # ── LEFT PAGE: Topic-wise PYQ Log ──────────────────────────────────────
    pages.append(P(f"{subj_name}  \u2014  Topic-wise PYQ Log", H3))
    pages.append(HR(thick=0.4))
    pages.append(SP(4))
    pages.append(P(
        "For each topic, record total questions available, how many you attempted, "
        "how many were correct, and flag topics needing reattempt.", SMALL))
    pages.append(SP(6))

    tl_hdr = hdr(["Topic","Total Qs","Attempted","Correct","Wrong",
                  "Accuracy %","Reattempt?","Resolved?"])
    tl_rows = [tl_hdr] + [
        [Paragraph(t, BODY),"","","","","",
         cbP(CHK, BODY), cbP(CHK, BODY)]
        for t in topics
    ]
    t1w = 2.1*inch
    rest = (BODY_W - t1w) / 7
    tl_cw = [t1w] + [rest]*7
    tl_t = std_table(tl_rows, tl_cw)
    tl_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),
        ("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),
        ("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
        ("LEFTPADDING",(0,0),(-1,-1),5),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),
        ("ALIGN",(1,1),(-1,-1),"CENTER"),
        ("FONTSIZE",(0,0),(-1,-1),8),
    ]))
    pages.append(tl_t)
    pages.append(SP(10))

    # Subject-level totals bar
    tot_hdr = hdr(["Total Attempted","Total Correct","Total Wrong","Overall Accuracy %","Target Accuracy %"])
    tot_rows = [tot_hdr, ["","","","",""]]
    tot_cw = [BODY_W/5]*5
    tot_t = Table(tot_rows, colWidths=tot_cw, rowHeights=[None, 28])
    tot_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),
        ("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("BOX",(0,0),(-1,-1),0.5,LGRAY),
        ("LINEAFTER",(0,0),(-2,-1),0.5,LGRAY),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ]))
    pages.append(tot_t)
    pages.append(SP(8))
    pages.append(notes_block("Weak Topics — Priority Revision List", H4, 3))
    pages.append(PageBreak())

    # ── RIGHT PAGE: Session Sheets (3 sessions) ───────────────────────────
    pages.append(P(f"{subj_name}  \u2014  PYQ Session Log", H3))
    pages.append(HR(thick=0.4))
    pages.append(SP(4))

    for sess_n in range(1, 4):
        # Session header bar
        sh_row = [[
            Paragraph(f"Session  {sess_n}", _STY_SESSION_HDR),
            Paragraph("Date: ___________", BODY),
            Paragraph("Years Covered: ___________", BODY),
            Paragraph("Duration: ________", BODY),
        ]]
        sh_t = Table(sh_row, colWidths=[0.9*inch,1.5*inch,2.0*inch,BODY_W-4.4*inch])
        sh_t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,-1),XGRAY),
            ("BOX",(0,0),(-1,-1),0.6,DGRAY),
            ("LINEAFTER",(0,0),(-2,-1),0.5,LGRAY),
            ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
            ("LEFTPADDING",(0,0),(-1,-1),6),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("FONTSIZE",(0,0),(-1,-1),8.5),
        ]))
        pages.append(sh_t)
        pages.append(SP(4))

        # Metrics row
        m_hdr = hdr(["Attempted","Correct","Wrong","Skipped","Accuracy %","Marks Scored"])
        m_rows = [m_hdr, ["","","","","",""]]
        m_cw = [BODY_W/6]*6
        m_t = Table(m_rows, colWidths=m_cw, rowHeights=[None, 26])
        m_t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),XGRAY),
            ("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
            ("BOX",(0,0),(-1,-1),0.5,LGRAY),
            ("LINEAFTER",(0,0),(-2,-1),0.5,LGRAY),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),
            ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8),
            ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
        ]))
        pages.append(m_t)
        pages.append(SP(4))

        # Mistake types + hardest question on same row
        mc_row = [[
            cbP(f"Mistake Types:   {CHK} Concept   {CHK} Formula   {CHK} Calculation   "
                f"{CHK} Silly   {CHK} Time   {CHK} Guessing", SMALL),
            cbP(f"{CHK} MCQ   {CHK} MSQ   {CHK} NAT", SMALL),
        ]]
        mc_t = Table(mc_row, colWidths=[BODY_W*0.68, BODY_W*0.32])
        mc_t.setStyle(TableStyle([
            ("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2),
            ("LEFTPADDING",(0,0),(-1,-1),4),
            ("LINEBELOW",(0,0),(-1,-1),0.5,LGRAY),
        ]))
        pages.append(mc_t)
        pages.append(SP(3))

        # Key insight — 2 ruled lines
        pages.append(ruled_lines(2, label="Key Insight / Concept Gap"))
        pages.append(SP(8 if sess_n < 3 else 4))

    # Reattempt planner at bottom of session page
    pages.append(P("Topics to Reattempt  (from this subject)", H4))
    ra_hdr = hdr(["Topic","Error Type","Reattempt Date","Resolved?"])
    ra_rows = [ra_hdr] + [
        ["","",
         "", cbP(f"{CHK} Yes  {CHK} No", SMALL)]
        for _ in range(5)
    ]
    ra_cw = [2.2*inch,1.6*inch,1.6*inch,BODY_W-5.4*inch]
    story_ra = std_table(ra_rows, ra_cw)
    pages.append(story_ra)
    pages.append(PageBreak())
    return pages

for subj_name, topics in PYQ_SUBJECTS:
    story.extend(pyq_subject_spread(subj_name, topics))

# ── Overall Reattempt Tracker (cross-subject) ───────────────────────────────
story.append(set_section("PYQ Tracker"))
story.append(P("Cross-Subject PYQ Reattempt Tracker", H3))
story.append(HR(thick=0.4))
story.append(SP(4))
story.append(P(
    "Consolidate all flagged questions here. Prioritize by marks lost. "
    "Review this page before every revision session.", SMALL))
story.append(SP(6))
crt_hdr = hdr(["Subject","Topic","Year &amp; Q#","Error Type","Marks Lost","Reattempt Date","Resolved?"])
crt_rows = [crt_hdr] + [
    ["","","","","","", cbP(f"{CHK}", BODY)]
    for _ in range(22)
]
crt_cw = [1.1*inch,1.2*inch,0.8*inch,1.0*inch,0.7*inch,0.95*inch,BODY_W-5.75*inch]
story.append(std_table(crt_rows, crt_cw))

# 4 continuation pages
for _crt_pg in range(2, 6):
    story.append(PageBreak())
    story.append(P(f"Cross-Subject PYQ Reattempt Tracker  \u2014  (continued {_crt_pg}/5)", H3))
    story.append(HR(thick=0.4))
    story.append(SP(6))
    _crt_cont_rows = [crt_hdr] + [
        ["","","","","","", cbP(f"{CHK}", BODY)]
        for _ in range(22)
    ]
    story.append(std_table(_crt_cont_rows, crt_cw))

story.append(PageBreak())

story.append(P("Overall PYQ Mistake Pattern Summary", H3))
story.append(HR(thick=0.4))
story.append(SP(6))

# Cross-subject mistake frequency
mf_hdr = hdr(["Mistake Type","Engg Math","Elec.C","EMF","S&S","E.Mach","Pwr.S","Ctrl","Pwr.E","Ana.D","M&I","GA","Total"])
mf_types = ["Concept Error","Formula Error","Calculation Error","Silly Mistake","Time Pressure","Guessing"]
mf_rows = [mf_hdr] + [[Paragraph(m,BODY)] + [""]*12 for m in mf_types]
mf_cw   = [1.25*inch] + [(BODY_W-1.25*inch)/12]*12
mf_t    = std_table(mf_rows, mf_cw)
mf_t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),
    ("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),
    ("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),
    ("FONTSIZE",(0,0),(-1,-1),7.5),
    ("ALIGN",(1,1),(-1,-1),"CENTER"),
    ("LEFTPADDING",(0,0),(-1,-1),3),
]))
story.append(mf_t)
story.append(SP(10))
story.append(notes_block("Top 5 Highest-Impact Topics to Revise  (most marks lost)", H4, 3))
story.append(SP(6))
story.append(notes_block("Key Takeaways &amp; Strategy Adjustments", H4, 4))
story.append(PageBreak())

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — ERROR ANALYSIS LOGBOOK
# ══════════════════════════════════════════════════════════════════════════════
story.extend(section_divider("4", "Error Analysis Logbook",
    "Find Patterns.\nRemove Weaknesses.\nImprove Retention."))

def error_log_page(page_n):
    s = [PageBreak()] if page_n > 1 else []
    s.append(P(f"Error Analysis Logbook \u2014 Page {page_n}", H3))
    s.append(HR(thick=0.4))
    s.append(SP(4))
    ea_hdr = [Paragraph(c,CAP) for c in
              ["Date","Subject","Topic","Source","Error Type","Root Cause",
               "Retested","Resolved"]]
    ea_rows = [ea_hdr] + [
        ["","","","","","",cbP(CHK,BODY),cbP(CHK,BODY)]
        for _ in range(16)
    ]
    ea_cw = [0.65*inch,0.75*inch,0.9*inch,0.85*inch,0.85*inch,
             BODY_W-5.65*inch,0.65*inch,0.65*inch]
    ea_t = Table(ea_rows, colWidths=ea_cw, rowHeights=[None]+[22]*16)
    ea_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),3),
        ("ALIGN",(7,1),(-1,-1),"CENTER"),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),
        ("FONTSIZE",(0,0),(-1,-1),7.5),
        ("WORDWRAP",(0,0),(-1,-1),True),
    ]))
    s.append(ea_t)
    s.append(SP(8))
    s.append(notes_block("Recurring Mistake Patterns Observed", H4, 3))
    s.append(SP(6))
    s.append(notes_block("Lessons Learned", H4, 3))
    return s

for pg in range(1, 9):
    story.extend(error_log_page(pg))

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — MOCK TEST ANALYTICS
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("5", "Mock Test Analytics",
    "Diagnose Performance.\nImprove Scores.\nBuild Consistency."))

def mock_worksheet(n):
    # ── Page 1: Stats + Section-wise Performance + Mistake Breakdown ──────────
    s = [PageBreak()] if n > 1 else []
    s.append(P(f"Mock Test Review \u2014 Mock #{n:02d}", H3))
    s.append(HR(thick=0.4))
    s.append(SP(6))
    s.append(field_table([
        "Mock Number","Date","Target Score","Actual Score",
        "Score Gap","Target AIR","Estimated AIR","Percentile",
        "Previous Mock Score","Score Improvement %",
    ], label_w=2.2*inch))
    s.append(SP(8))
    s.append(P("Section-wise Performance", H4))
    sp_hdr = [Paragraph(c,CAP) for c in ["Section","Attempted","Correct","Wrong","Accuracy %","Marks"]]
    sp_rows = [sp_hdr] + [
        [Paragraph(sn,BODY),"","","","",""]
        for sn in ["Engineering Mathematics","General Aptitude",
                   "Electric Circuits","Electromagnetic Fields","Signals & Systems",
                   "Electrical Machines","Power Systems","Control Systems",
                   "Power Electronics","Analog & Digital Elec.","Measurements & Instr."]
    ]
    sp_cw = [2.0*inch]+[(BODY_W-2.0*inch)/5]*5
    sp_t = Table(sp_rows, colWidths=sp_cw, rowHeights=[None]+[18]*11)
    sp_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2),
        ("LEFTPADDING",(0,0),(-1,-1),5),
        ("ALIGN",(1,1),(-1,-1),"CENTER"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8),
    ]))
    s.append(sp_t)
    s.append(SP(6))
    s.append(P("Mistake Breakdown", H4))
    s.append(two_col_checkbox(
        ["Concept Mistakes","Time Pressure","Panic Guessing"],
        ["Calculation Errors","Silly Mistakes","Misread Questions"]
    ))

    # ── Page 2: Reflection & Analysis ────────────────────────────────────────
    s.append(PageBreak())
    _ref_hdr = Table(
        [[Paragraph(f"Mock #{n:02d}  \u2014  Reflection &amp; Analysis", sty(
            f"_mref{n}", fontSize=10, leading=14, fontName="LS-B", textColor=colors.white)),
          Paragraph("continued from previous page", sty(
            f"_mref2{n}", fontSize=7.5, leading=11, fontName="LS",
            textColor=colors.HexColor("#AAAAAA"), alignment=TA_RIGHT))]],
        colWidths=[BODY_W*0.65, BODY_W*0.35]
    )
    _ref_hdr.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,-1), DGRAY),
        ("TOPPADDING",    (0,0),(-1,-1), 7),
        ("BOTTOMPADDING", (0,0),(-1,-1), 7),
        ("LEFTPADDING",   (0,0),(-1,-1), 10),
        ("RIGHTPADDING",  (0,0),(-1,-1), 8),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]))
    s.append(_ref_hdr)
    s.append(SP(10))

    for label, lines in [
        ("Top 5 Improvements This Mock", 4),
        ("Strong Areas", 4),("Weak Areas", 4),
        ("Strategy For Next Mock", 6),
    ]:
        s.append(notes_block(label, H4, lines))
    return s

for i in range(1, 16):  # FIX 5: 15 mock worksheets
    story.extend(mock_worksheet(i))
    if i % 5 == 0:
        story.append(PageBreak())
        story.append(P(f"Performance Trend \u2014 Mocks {i-4} to {i}", H3))
        story.append(HR(thick=0.4))
        story.append(SP(6))
        t_cols = [f"Mock {i-4}",f"Mock {i-3}",f"Mock {i-2}",f"Mock {i-1}",f"Mock {i}"]
        trend_hdr = [Paragraph(c,CAP) for c in t_cols]
        trend_rows = [
            trend_hdr,
            [Paragraph("Score",LABEL),"","","",""],
            [Paragraph("AIR Est.",LABEL),"","","",""],
            [Paragraph("Accuracy %",LABEL),"","","",""],
        ]
        tr_cw = [BODY_W/5]*5
        trend_t = Table(trend_rows, colWidths=tr_cw, rowHeights=[None,28,28,28])
        trend_t.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
            ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
            ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),
            ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
        ]))
        story.append(trend_t)
        story.append(SP(12))

        # ── Labelled score progress graph ─────────────────────────────────────
        story.append(P("Score Progress Graph", H4))
        story.append(SP(4))

        _Y_VALS   = [100, 90, 80, 70, 60, 50, 40, 30, 20, 10, 0]
        _M_NUMS   = list(range(i-4, i+1))   # e.g. [1,2,3,4,5]
        _G_ROW_H  = 30
        _G_LABEL_W = 0.38*inch
        _G_COL_W  = (BODY_W - _G_LABEL_W) / 5

        _STY_YL = sty(f"_tyl{i}", fontSize=7.5, leading=10, alignment=TA_RIGHT,
                       fontName="LS", textColor=DGRAY)
        _STY_XL = sty(f"_txl{i}", fontSize=8,   leading=10, alignment=TA_CENTER,
                       fontName="LS-B", textColor=DGRAY)

        # Data rows: Y-label + 5 empty plotting cells
        _g_rows = [[Paragraph(str(y), _STY_YL)] + [""] * 5
                   for y in _Y_VALS]
        # X-axis label row
        _g_rows.append([Paragraph("Score", _STY_YL)] +
                       [Paragraph(f"Mock {m}", _STY_XL) for m in _M_NUMS])

        _g_cw = [_G_LABEL_W] + [_G_COL_W] * 5
        _g_rh = [_G_ROW_H] * len(_Y_VALS) + [16]

        _g_t = Table(_g_rows, colWidths=_g_cw, rowHeights=_g_rh)
        _g_t.setStyle(TableStyle([
            # Outer box
            ("BOX",        (1,0), (-1,-2), 0.8, DGRAY),
            # Vertical grid lines between mock columns
            ("LINEAFTER",  (1,0), (-2,-2), 0.5, LGRAY),
            # Horizontal grid lines between score rows
            ("LINEBELOW",  (1,0), (-1,-3), 0.3, LGRAY),
            # Highlight rows at 70 (index 3) and 50 (index 5)
            ("LINEBELOW",  (1,3), (-1,3),  0.9, MGRAY),
            ("LINEBELOW",  (1,5), (-1,5),  0.9, MGRAY),
            # Light shading on 70+ zone (rows 0–3)
            ("BACKGROUND", (1,0), (-1,3),  colors.HexColor("#F5F5F5")),
            # Y-axis labels
            ("ALIGN",      (0,0), (0,-1),  "RIGHT"),
            ("VALIGN",     (0,0), (-1,-2), "MIDDLE"),
            ("RIGHTPADDING",(0,0),(0,-1),  5),
            ("LEFTPADDING", (1,0),(-1,-1), 0),
            ("TOPPADDING",  (0,0),(-1,-1), 0),
            ("BOTTOMPADDING",(0,0),(-1,-1),0),
            # X-axis row
            ("TOPPADDING",  (0,-1),(-1,-1), 4),
            ("FONTNAME",   (0,0),(-1,-1),  "LS"),
            ("FONTSIZE",   (0,0),(-1,-1),  7.5),
        ]))
        story.append(_g_t)
        story.append(SP(4))
        story.append(P(
            "\u2014\u2014  Shaded zone = target range (70+)  "
            "\u00b7  Plot your score for each mock and connect the dots",
            sty(f"_tleg{i}", fontSize=7.5, fontName="LS", textColor=MGRAY, leading=11)))

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 — REVISION CYCLE TRACKER
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("6", "Revision Cycle Tracker",
    "Strengthen Retention.\nImprove Recall.\nBuild Mastery."))

def rev_tracker_page(n):
    s = [PageBreak()] if n > 1 else []
    s.append(P(f"Revision Cycle Tracker \u2014 Page {n}", H3))
    s.append(HR(thick=0.4))
    s.append(SP(4))
    rv_hdr = [Paragraph(c,CAP) for c in
              ["Topic / Subtopic","Rev 1 Date","Ret. %","Rev 2 Date","Ret. %","Rev 3 Date","Ret. %","M"]]
    rv_rows = [rv_hdr]+[["","","","","","","",""] for _ in range(16)]
    rv_cw = [1.85*inch,0.8*inch,0.5*inch,0.8*inch,0.5*inch,0.8*inch,0.5*inch,0.5*inch]
    rv_t = Table(rv_rows, colWidths=rv_cw, rowHeights=[None]+[22]*16)
    rv_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
        ("LEFTPADDING",(0,0),(-1,-1),4),
        ("ALIGN",(1,1),(-1,-1),"CENTER"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8),
    ]))
    s.append(rv_t)
    s.append(SP(8))
    s.append(notes_block("Notes &amp; Priority Topics for Next Revision", H4, 4))
    return s

for pg in range(1, 9):
    story.extend(rev_tracker_page(pg))

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7 — 90-DAY SPRINT PLANNER (WEEKLY REVIEWS)
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("7", "90-Day Sprint Planner \u2014 Weekly Reviews",
    "Execute Weekly.\nImprove Consistently.\nFinish Strong."))

def weekly_review(week_n, start_day, end_day):
    s = [PageBreak()] if week_n > 1 else []
    s.append(P(f"Weekly Review \u2014 Week {week_n}  (Day {start_day} \u2013 Day {end_day})", H3))
    s.append(HR(thick=0.4))
    s.append(SP(4))

    # Compact 2-column stats bar — saves ~44pt vs single-column field_table
    _SW = sty(f"_wlbl{week_n}", fontSize=8, leading=11, fontName="LS-B", textColor=DGRAY)
    _SV = sty(f"_wval{week_n}", fontSize=8, leading=11, fontName="LS", textColor=BLACK)
    _stats = Table([
        [Paragraph("Week Dates (From \u2013 To)", _SW), "",
         Paragraph("Total Study Hours", _SW), ""],
        [Paragraph("Average Focus Rating (1\u201310)", _SW), "",
         Paragraph("PYQs Solved This Week", _SW), ""],
        [Paragraph("Mocks Reviewed", _SW), "", "", ""],
    ], colWidths=[1.9*inch, 1.4*inch, 1.9*inch, BODY_W-5.2*inch],
       rowHeights=[22, 22, 22])
    _stats.setStyle(TableStyle([
        ("LINEBELOW", (0,0),(-1,-1), 0.5, LGRAY),
        ("LINEBELOW", (0,0),(0,-1),  0.4, colors.white),
        ("LINEBELOW", (2,0),(2,-1),  0.4, colors.white),
        ("TOPPADDING",(0,0),(-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 0),
        ("LEFTPADDING",(0,0),(-1,-1), 2),
        ("VALIGN",   (0,0),(-1,-1), "BOTTOM"),
        ("FONTSIZE", (0,0),(-1,-1), 8),
    ]))
    s.append(_stats)
    s.append(SP(3))

    # Targets vs Actual table — 5 data rows to ensure single-page fit
    s.append(P("Weekly Targets vs Actual", H4))
    tgt_hdr = [Paragraph(c,CAP) for c in ["Subject / Topic","Planned Hrs","Actual Hrs","Done?"]]
    tgt_rows = [tgt_hdr] + [["","","",cbP(f"{CHK}",BODY)] for _ in range(5)]
    tgt_cw = [BODY_W-3.1*inch, 1.0*inch, 1.0*inch, 1.1*inch]
    tgt_t = Table(tgt_rows, colWidths=tgt_cw, rowHeights=[None]+[None]*5)
    tgt_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
        ("LEFTPADDING",(0,0),(-1,-1),5),
        ("ALIGN",(1,1),(2,-1),"CENTER"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
    ]))
    s.append(tgt_t)
    s.append(SP(3))

    for label, lines in [
        ("Wins This Week", 3),
        ("Weak Topics to Revisit Next Week", 2),
    ]:
        s.append(notes_block(label, H4, lines))
        s.append(SP(3))

    s.append(notes_block("Action Plan for Next Week", H4, 10))
    return s

# 13 weekly reviews covering 90 days (weeks 1-12 = days 1-84, week 13 = days 85-90)
for week_n in range(1, 14):
    start_day = (week_n - 1) * 7 + 1
    end_day = min(week_n * 7, 90)
    story.extend(weekly_review(week_n, start_day, end_day))

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 8 — MONTHLY REVIEW
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("8", "Monthly Review",
    "Review Progress.\nIdentify Gaps.\nImprove Execution."))

months_review = [
    "June 2026","July 2026","August 2026","September 2026",
    "October 2026","November 2026","December 2026",
    "January 2027","February 2027"
]
for _mi, month in enumerate(months_review):
    if _mi > 0:  # section_divider already ends with PageBreak
        story.append(PageBreak())
    story.append(P(f"Monthly Review \u2014 {month}", H3))
    story.append(HR(thick=0.4))
    story.append(SP(6))
    story.append(field_table([
        "Total Study Hours","Mocks Taken","Average Accuracy %","Average Mock Score",
        "Syllabus Progress %","Best Subject","Weakest Subject",
    ], label_w=2.4*inch))
    story.append(SP(8))
    for label, lines in [
        ("Top Mistakes This Month", 4),
        ("Improvement Areas", 4),
        ("Next Month Focus Plan", 4),
        ("Monthly Reflection", 4),
    ]:
        story.append(notes_block(label, H4, lines))
        story.append(SP(4))

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 9 — AIR PROGRESS DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
story.append(PageBreak())
story.extend(section_divider("9", "AIR Progress Dashboard",
    "Track Performance.\nMeasure Growth.\nMonitor Rank Improvement."))

story.append(P("AIR Progress Tracker", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
air_hdr = [Paragraph(c,CAP) for c in
           ["Month","Target Score","Actual Score","Target AIR","Actual AIR","Remarks"]]
air_rows = [air_hdr]+[[Paragraph(m,BODY),"","","","",""] for m in [
    "Jun 2026","Jul 2026","Aug 2026","Sep 2026","Oct 2026",
    "Nov 2026","Dec 2026","Jan 2027","Feb 2027",
]]
air_cw = [1.2*inch,1.1*inch,1.1*inch,1.0*inch,1.0*inch,BODY_W-5.4*inch]
air_t = Table(air_rows, colWidths=air_cw, rowHeights=[None]+[22]*9)
air_t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ("LEFTPADDING",(0,0),(-1,-1),5),
    ("ALIGN",(1,1),(-2,-1),"CENTER"),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
]))
story.append(air_t)

story.append(PageBreak())
story.append(P("Score Progress Graph", H3))
story.append(HR(thick=0.4))
story.append(SP(4))
story.append(P(
    "Plot your mock score after each test. Connect the dots to see your trajectory. "
    "Aim to cross 50 by Mock 5 and 70 by Mock 10.",
    SMALL))
story.append(SP(8))

_Y_STEPS   = [100, 90, 80, 70, 60, 50, 40, 30, 20, 10, 0]
_N_MOCKS   = 15
_ROW_H     = 26
_LABEL_W   = 0.38*inch
_DATA_W    = (BODY_W - _LABEL_W) / _N_MOCKS

_STY_YLABEL = sty("_air_yl", fontSize=7, leading=9, alignment=TA_RIGHT,
                   fontName="LS", textColor=DGRAY)
_STY_XLABEL = sty("_air_xl", fontSize=7, leading=9, alignment=TA_CENTER,
                   fontName="LS", textColor=DGRAY)

_chart_rows = []
for y_val in _Y_STEPS:
    row = [Paragraph(str(y_val), _STY_YLABEL)]
    row += [""] * _N_MOCKS
    _chart_rows.append(row)

_xlabel_row = [Paragraph("\u2191", _STY_YLABEL)]
for m in range(1, _N_MOCKS + 1):
    _xlabel_row.append(Paragraph(str(m), _STY_XLABEL))
_chart_rows.append(_xlabel_row)

_chart_cw = [_LABEL_W] + [_DATA_W] * _N_MOCKS
_chart_rh  = [_ROW_H] * len(_Y_STEPS) + [14]

_chart_t = Table(_chart_rows, colWidths=_chart_cw, rowHeights=_chart_rh)
_chart_t.setStyle(TableStyle([
    ("BOX",        (1,0), (-1,-2), 0.8, DGRAY),
    ("LINEAFTER",  (1,0), (-2,-2), 0.3, LGRAY),
    ("LINEBELOW",  (1,0), (-1,-3), 0.3, LGRAY),
    ("LINEBELOW",  (1,3), (-1,3),  0.8, MGRAY),
    ("LINEBELOW",  (1,5), (-1,5),  0.8, MGRAY),
    ("BACKGROUND", (1,0), (-1,3),  colors.HexColor("#F8F8F8")),
    ("ALIGN",      (0,0), (0,-1),  "RIGHT"),
    ("VALIGN",     (0,0), (-1,-2), "MIDDLE"),
    ("RIGHTPADDING",(0,0),(0,-1),  4),
    ("LEFTPADDING", (1,0),(-1,-1), 0),
    ("TOPPADDING",  (0,0),(-1,-1), 0),
    ("BOTTOMPADDING",(0,0),(-1,-1),0),
    ("TOPPADDING",  (0,-1),(-1,-1), 3),
    ("FONTNAME",   (0,0),(-1,-1),  "LS"),
    ("FONTSIZE",   (0,0),(-1,-1),  7),
]))
story.append(_chart_t)
story.append(SP(4))

_legend_row = [[
    Paragraph("\u2014\u2014  Target zone (70+)", sty("_air_lg1", fontSize=7.5, fontName="LS",
               textColor=MGRAY, leading=11)),
    Paragraph("Mock number shown on X-axis  \u00b7  Score (0\u2013100) on Y-axis  \u00b7  "
              "Plot your score after each mock and connect the dots",
              sty("_air_lg2", fontSize=7.5, fontName="LS", textColor=MGRAY, leading=11)),
]]
_leg_t = Table(_legend_row, colWidths=[1.6*inch, BODY_W-1.6*inch])
_leg_t.setStyle(TableStyle([
    ("TOPPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),0),
    ("LEFTPADDING",(0,0),(-1,-1),2),
]))
story.append(_leg_t)
story.append(SP(8))
story.append(notes_block("Notes:", LABEL, 3))

story.append(PageBreak())
story.append(P("Milestone Achievement Tracker", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
milestones = [
    "Finish Engineering Mathematics Syllabus",
    "Complete all PYQs for one subject",
    "Complete all PYQs for all subjects",
    "First Full Mock Attempted",
    "Score above 60 on a mock",
    "Score above 70 on a mock",
    "Score above 80 on a mock",
    "Complete Rev 1 for all subjects",
    "Complete Rev 3 for all subjects",
    "Complete Final Formula Revision",
    "Complete Final 30-Day Countdown",
    "Exam Day \u2014 You Did It!",
]
ms_hdr = [Paragraph(c,CAP) for c in ["Milestone","Target Date","Achieved","Date Achieved"]]
ms_rows = [ms_hdr]+[
    [Paragraph(m,BODY),"",cbP(CHK,BODY),""] for m in milestones
]
ms_cw = [3.0*inch,1.2*inch,0.8*inch,BODY_W-5.0*inch]
ms_t = Table(ms_rows, colWidths=ms_cw, rowHeights=[None]+[22]*len(milestones))
ms_t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ("LEFTPADDING",(0,0),(-1,-1),5),
    ("ALIGN",(2,1),(2,-1),"CENTER"),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
]))
story.append(ms_t)
story.append(PageBreak())

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 10 — FINAL 30-DAY COUNTDOWN
# ══════════════════════════════════════════════════════════════════════════════
story.extend(section_divider("10", "Final 30-Day Countdown",
    "Refine Revision.\nImprove Confidence.\nPrepare Calmly."))

for _ph_idx, (phase_title, phase_days, focus, approach_points) in enumerate([
    ("Day 30 to Day 21 \u2014 Intensive Revision Phase",
     list(range(30,20,-1)),
     "Focus: Complete Rev 3 for all subjects. Solve PYQs topic-by-topic. "
     "Take one full mock per week and analyze thoroughly.",
     [
        "Open your Subject Reflection blocks and start with the Weak Areas listed there "
        "\u2014 not a fresh top-to-bottom revision.",
        "Complete Rev 3 for each subject using your existing revision notes. This is refresh, "
        "not relearning.",
        "Reattempt every flagged question from your Cross-Subject PYQ Reattempt Tracker. If "
        "you get it wrong again, that topic needs targeted study \u2014 not just another "
        "revision pass.",
        "Take one full mock this week and complete its reflection notes immediately afterward.",
        "End each day by reviewing 2\u20133 entries from your Error Analysis Logbook and "
        "consciously avoiding those mistakes tomorrow.",
     ]),
    ("Day 20 to Day 11 \u2014 Consolidation Phase",
     list(range(20,10,-1)),
     "Focus: Formula reinforcement. Weak topic elimination. "
     "Two full mocks per week. Daily PYQ sessions.",
     [
        "Shift from \u2018covering everything\u2019 to \u2018strengthening what you know\u2019 "
        "\u2014 depth over breadth now.",
        "Each day, pick one high-weightage subject for a rapid 15\u201320 minute formula and "
        "concept recall pass \u2014 no new learning.",
        "Increase to two mocks this week. After each, update your AIR Progress Tracker and "
        "Score Progress Graph.",
        "Identify your three lowest-scoring subjects from recent mocks and give each 30 "
        "extra minutes daily.",
        "Reduce new PYQ practice \u2014 shift toward reviewing questions you have already "
        "attempted.",
     ]),
    ("Day 10 to Day 1 \u2014 Final Sprint Phase",
     list(range(10,0,-1)),
     "Focus: Light revision only. No new topics. Formula cards. "
     "One mock per 2 days maximum. Sleep 7\u20138 hours. Stay calm.",
     [
        "Stop starting new topics. Anything not learned by Day 10 isn\u2019t worth starting now.",
        "Light revision only \u2014 2\u20133 hours per day maximum. Quality over quantity.",
        "Each evening, pick a maximum of 3 topics to revise and stick to only those \u2014 "
        "consolidate, don\u2019t cram.",
        "Prioritize 7\u20138 hours of sleep and light physical activity \u2014 your brain "
        "consolidates memory during rest.",
        "Day 1: no studying after lunch. Organize your exam kit, relax, and trust your "
        "preparation.",
     ]),
]):
    if _ph_idx > 0:
        story.append(PageBreak())
    story.append(P(phase_title, H3))
    story.append(HR(thick=0.4))
    story.append(SP(4))
    story.append(P(focus, BODYJ))
    story.append(SP(8))
    cd_hdr = [Paragraph(c,CAP) for c in ["Day","Date","Primary Focus","PYQ/Mock","Confidence","Done"]]
    cd_rows = [cd_hdr]+[
        [Paragraph(f"Day {d}",BODY),"","","",Paragraph("__ / 10",SMALL),cbP(CHK,BODY)]
        for d in phase_days
    ]
    cd_cw = [0.65*inch,0.85*inch,2.15*inch,1.05*inch,0.85*inch,0.6*inch]
    cd_t = Table(cd_rows, colWidths=cd_cw, rowHeights=[None]+[22]*len(phase_days))
    cd_t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
        ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
        ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
        ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
        ("LEFTPADDING",(0,0),(-1,-1),4),
        ("ALIGN",(4,1),(-1,-1),"CENTER"),
        ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8),
    ]))
    story.append(cd_t)
    story.append(SP(10))

    # Recommended Approach — guidance text, no filling in required
    story.append(P("Recommended Approach", H4))
    _STY_RA = sty(f"_ra{_ph_idx}", fontSize=8.5, leading=13, fontName="LS", textColor=DGRAY, spaceAfter=2)
    for pt in approach_points:
        story.append(P(f"\u2022  {pt}", _STY_RA))

story.append(PageBreak())

story.append(P("Final Revision Checklist", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
final_checks = [
    "Engineering Mathematics \u2014 Formula Revision Complete",
    "Electric Circuits \u2014 Theorems & AC Formulas Revised",
    "Electromagnetic Fields \u2014 Maxwell Equations Revised",
    "Signals & Systems \u2014 Transform Properties Revised",
    "Electrical Machines \u2014 Equivalent Circuits Revised",
    "Power Systems \u2014 Fault & Stability Formulas Revised",
    "Control Systems \u2014 Bode/Root Locus Rules Revised",
    "Power Electronics \u2014 Converter Waveforms Revised",
    "Analog & Digital Elec. \u2014 Op-Amp & Logic Revised",
    "Measurements & Instr. \u2014 Bridge Circuits Revised",
    "General Aptitude \u2014 Speed Shortcuts Revised",
    "PYQ Revision \u2014 All Flagged Questions Reattempted",
    "Error Logbook \u2014 All Recurring Errors Reviewed",
    "Mock Analysis \u2014 Strategy Notes Reviewed",
    "Sleep Schedule \u2014 Stabilized to Exam Timing",
    "Exam Strategy \u2014 Finalized and Written Down",
]
story.append(checkbox_list(final_checks))

story.append(PageBreak())
story.append(P("Exam Strategy Sheet", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
for label, lines in [
    ("Opening Strategy (first 15 minutes)", 3),
    ("Question Attempt Order", 3),
    ("Time Allocation per Section", 3),
    ("Guessing Strategy (when to attempt / skip)", 3),
    ("Panic Management Protocol", 3),
    ("Final Instructions to Myself", 4),
]:
    story.append(notes_block(label, H4, lines))
    story.append(SP(4))

story.append(PageBreak())
story.append(P("Pre-Exam Confidence Tracker", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
conf_hdr = [Paragraph(c,CAP) for c in ["Day","Confidence (1\u201310)","What Boosted Confidence","What to Work On"]]
conf_rows = [conf_hdr]+[
    [Paragraph(f"Day {d}",BODY),"","",""]
    for d in range(10,0,-1)
]
conf_cw = [0.7*inch,1.2*inch,2.4*inch,BODY_W-4.3*inch]
conf_t = Table(conf_rows, colWidths=conf_cw, rowHeights=[None]+[24]*10)
conf_t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ("LEFTPADDING",(0,0),(-1,-1),5),
    ("ALIGN",(1,1),(1,-1),"CENTER"),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
]))
story.append(conf_t)
story.append(PageBreak())

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 11 — EXAM WEEK CHECKLIST
# ══════════════════════════════════════════════════════════════════════════════
story.extend(section_divider("11", "Exam Week Checklist",
    "Stay Organized.\nStay Calm.\nExecute Smartly."))

story.append(P("Exam Day Essentials Checklist", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
story.append(two_col_checkbox(
    ["Admit Card \u2014 Printed (2 copies)","Government Photo ID \u2014 Ready",
     "Exam Center Address \u2014 Confirmed","Travel Route \u2014 Planned & Tested",
     "Backup Transport \u2014 Arranged","Water Bottle \u2014 Packed",
     "Light Snacks \u2014 Arranged","Stationery \u2014 Pencils, Pen, Eraser"],
    ["Sleep Schedule \u2014 Aligned to Exam Time","Wake-Up Alarm \u2014 Set (multiple)",
     "Formula Revision \u2014 Complete","Revision Schedule \u2014 Finalized",
     "Emergency Contacts \u2014 Saved","Exam Strategy \u2014 Memorized",
     "Positive Mindset \u2014 Activated","Arrival Plan \u2014 45 min before"],
))
story.append(SP(10))
story.append(P("Exam Center Details", H3))
story.append(HR(thick=0.4))
story.append(SP(4))
story.append(field_table([
    "Exam Center Name","Exam Center Address",
    "City","Reporting Time","Exam Start Time",
    "Distance from Home","Travel Duration","Mode of Transport",
], label_w=2.2*inch))

story.append(PageBreak())
story.append(P("Exam Week Day-by-Day Planner", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
ew_hdr = [Paragraph(c,CAP) for c in ["Day","Date","Morning Plan","Evening Plan","Sleep Time"]]
ew_rows = [ew_hdr]+[[Paragraph(f"Day {d}",BODY),"","","",""] for d in range(7,0,-1)]
ew_cw = [0.6*inch,0.85*inch,2.05*inch,2.05*inch,BODY_W-5.55*inch]
ew_t = Table(ew_rows, colWidths=ew_cw, rowHeights=[None]+[30]*7)
ew_t.setStyle(TableStyle([
    ("BACKGROUND",(0,0),(-1,0),XGRAY),("LINEBELOW",(0,0),(-1,0),0.8,LGRAY),
    ("LINEBELOW",(0,1),(-1,-1),0.5,LGRAY),
    ("LINEBEFORE",(0,0),(-1,-1),0.5,LGRAY),("LINEAFTER",(-1,0),(-1,-1),0.5,LGRAY),
    ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ("LEFTPADDING",(0,0),(-1,-1),5),
    ("FONTNAME",(0,0),(-1,0),"LS-B"),("FONTSIZE",(0,0),(-1,-1),8.5),
]))
story.append(ew_t)
story.append(SP(8))
story.append(P("Emergency Contacts", H3))
story.append(HR(thick=0.4))
story.append(SP(4))
story.append(field_table(["Contact 1 (Name & Number)","Contact 2 (Name & Number)",
                           "Center Helpline","Transport Contact"], label_w=2.6*inch))
story.append(PageBreak())

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 12 — FINAL REFLECTION
# ══════════════════════════════════════════════════════════════════════════════
story.extend(section_divider("12", "Final Reflection",
    "Reflect Honestly.\nLearn Deeply.\nGrow Continuously."))

story.append(P("Final Reflection", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
for q in [
    "What worked best during my preparation?",
    "What would I have done differently?",
    "The biggest lessons I learned through this journey:",
    "How I handled my weakest moments:",
]:
    story.append(notes_block(q, H4, 6, extra_space=8))

story.append(PageBreak())
story.append(P("Message to My Future Self", H3))
story.append(HR(thick=0.4))
story.append(SP(6))
story.append(P(
    "Write freely. This is private. Future you will read this after results. "
    "Be honest, be proud, be kind to yourself.", SMALL))
story.append(SP(6))
story.append(ruled_lines(20))
story.append(SP(16))
story.append(HR(BODY_W*0.5, 1.5, BLACK))
story.append(SP(10))
story.append(P("You showed up. You tracked. You revised. You analyzed. You improved.",
               sty("end1", fontSize=10, leading=16, alignment=TA_CENTER,
                    fontName="LS-B")))
story.append(SP(6))
story.append(P("Whatever the result \u2014 this journey made you better.",
               sty("end2", fontSize=9.5, leading=15, alignment=TA_CENTER, textColor=DGRAY)))

# ══════════════════════════════════════════════════════════════════════════════
# BUILD
# ══════════════════════════════════════════════════════════════════════════════
doc.build(story, onFirstPage=_draw_hf, onLaterPages=_draw_hf)
print("PDF built.")

# ══════════════════════════════════════════════════════════════════════════════
# POST-PROCESSING: Strip ghost Helvetica/Symbol font declarations
# ──────────────────────────────────────────────────────────────────────────────
# ReportLab adds a default Helvetica (Type1, unembedded) entry to every page's
# /Font resource dictionary even though no text actually uses it. Print services
# like Pothi.com fail preflight on any unembedded font reference regardless of
# whether it is drawn. This block removes those ghost declarations via pypdf.
# ══════════════════════════════════════════════════════════════════════════════
from pypdf import PdfReader, PdfWriter
import os

_reader = PdfReader(OUTPUT)
_writer = PdfWriter()
_writer.clone_reader_document_root(_reader)

_removed = 0
for _page in _writer.pages:
    _res = _page.get('/Resources')
    if not _res:
        continue
    if hasattr(_res, 'get_object'):
        _res = _res.get_object()
    _fonts = _res.get('/Font')
    if not _fonts:
        continue
    if hasattr(_fonts, 'get_object'):
        _fonts = _fonts.get_object()
    for _key in list(_fonts.keys()):
        _fobj = _fonts[_key]
        if hasattr(_fobj, 'get_object'):
            _fobj = _fobj.get_object()
        _base = str(_fobj.get('/BaseFont', ''))
        if 'Helvetica' in _base or 'Symbol' in _base:
            del _fonts[_key]
            _removed += 1

_tmp = OUTPUT + '.tmp'
with open(_tmp, 'wb') as _f:
    _writer.write(_f)
os.replace(_tmp, OUTPUT)
print(f"Post-processing: removed {_removed} ghost font reference(s).")

# ══════════════════════════════════════════════════════════════════════════════
# VERIFICATION
# ══════════════════════════════════════════════════════════════════════════════
import subprocess

_r = PdfReader(OUTPUT)
_pg0 = _r.pages[0]
print(f"\n{'='*60}")
print(f"OUTPUT:     {OUTPUT}")
print(f"Pages:      {len(_r.pages)}")
print(f"Size:       {float(_pg0.mediabox.width)/72:.2f}\" × {float(_pg0.mediabox.height)/72:.2f}\"")
print(f"File size:  {os.path.getsize(OUTPUT)/1024/1024:.2f} MB")

_blank = [i+1 for i,pg in enumerate(_r.pages)
          if len((pg.extract_text() or '').strip()) < 15]
print(f"Blank pages: {_blank if _blank else 'none ✓'}")

_kw = [i+1 for i,pg in enumerate(_r.pages)
       if any(k in (pg.extract_text() or '') for k in ['Amazon','KDP','Kindle'])]
print(f"KDP refs:   {_kw if _kw else 'none ✓'}")

_res = subprocess.run(['pdffonts', OUTPUT], capture_output=True, text=True)
_lines = _res.stdout.strip().split('\n')
_unemb = [l for l in _lines[2:] if ' no ' in l]
print(f"Unembedded fonts: {_unemb if _unemb else 'none ✓'}")
print(f"{'='*60}")
print("Build complete.")

