"""DOCX generator — converts assembled markdown manuscript to Word document."""

from __future__ import annotations
import re
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _set_margins(doc: Document, top: float, bottom: float, left: float, right: float) -> None:
    for section in doc.sections:
        section.top_margin = Inches(top)
        section.bottom_margin = Inches(bottom)
        section.left_margin = Inches(left)
        section.right_margin = Inches(right)


def _add_page_break(doc: Document) -> None:
    para = doc.add_paragraph()
    run = para.add_run()
    run.add_break(docx.oxml.ns.OxmlElement('w:br'))


def _parse_table(lines: list[str]) -> list[list[str]] | None:
    """Parse markdown table lines into a 2D list."""
    rows = []
    for line in lines:
        if re.match(r"^\s*\|[-: |]+\|\s*$", line):
            continue
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(cells)
    return rows if len(rows) >= 1 else None


def markdown_to_docx(
    markdown_text: str,
    output_path: str,
    trim_size: str = "8x11",
    title: str = "Workbook",
) -> str:
    """Convert markdown manuscript to DOCX. Returns the output path."""
    try:
        import docx
    except ImportError:
        raise ImportError("Install python-docx: pip install python-docx")

    doc = Document()

    # Page size
    try:
        w_in, h_in = (float(x) for x in trim_size.split("x"))
    except (ValueError, AttributeError):
        w_in, h_in = 8.0, 11.0

    for section in doc.sections:
        section.page_width = Inches(w_in)
        section.page_height = Inches(h_in)

    _set_margins(doc, top=0.75, bottom=0.75, left=1.0, right=0.75)

    # Core styles
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)

    lines = markdown_text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]

        # Page break marker
        if "---PAGE_BREAK---" in line or (line.strip() == "---" and i > 0):
            doc.add_page_break()
            i += 1
            continue

        # Headings
        if line.startswith("#### "):
            doc.add_heading(line[5:].strip(), level=4)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)

        # Table detection
        elif line.strip().startswith("|"):
            table_lines = [line]
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("|"):
                table_lines.append(lines[j])
                j += 1
            rows = _parse_table(table_lines)
            if rows:
                n_cols = max(len(r) for r in rows)
                t = doc.add_table(rows=len(rows), cols=n_cols)
                t.style = "Table Grid"
                for ri, row in enumerate(rows):
                    for ci, cell_text in enumerate(row):
                        if ci < n_cols:
                            cell = t.cell(ri, ci)
                            cell.text = _strip_md_inline(cell_text)
                            if ri == 0:
                                for run in cell.paragraphs[0].runs:
                                    run.bold = True
            i = j
            continue

        # Checkbox lines
        elif line.strip().startswith("- [ ]") or line.strip().startswith("- [x]"):
            checked = "[x]" in line
            text = re.sub(r"- \[.?\]\s*", "", line).strip()
            p = doc.add_paragraph(style="List Bullet")
            p.add_run("☑ " if checked else "☐ " + text)

        # Bullet list
        elif line.strip().startswith("- "):
            doc.add_paragraph(line.strip()[2:], style="List Bullet")

        # Numbered list
        elif re.match(r"^\d+\.\s", line.strip()):
            doc.add_paragraph(re.sub(r"^\d+\.\s", "", line.strip()), style="List Number")

        # HR
        elif line.strip() == "---":
            p = doc.add_paragraph("─" * 60)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Bold/italic inline paragraph
        elif line.strip():
            p = doc.add_paragraph()
            _add_inline_runs(p, line.strip())

        i += 1

    out_path = str(output_path)
    doc.save(out_path)
    return out_path


def _strip_md_inline(text: str) -> str:
    """Remove markdown bold/italic markers."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    return text


def _add_inline_runs(para, text: str) -> None:
    """Add runs with bold/italic formatting from markdown."""
    parts = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            run = para.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("*") and part.endswith("*"):
            run = para.add_run(part[1:-1])
            run.italic = True
        elif part:
            para.add_run(part)
