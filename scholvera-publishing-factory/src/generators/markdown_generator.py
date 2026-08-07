"""Markdown manuscript generator — assembles sections with proper formatting."""

from __future__ import annotations
from pathlib import Path
from ..utils import load_markdown, save_markdown


def assemble_from_files(section_files: list[str], front_matter: str = "", back_matter: str = "") -> str:
    parts = []
    if front_matter:
        parts.append(front_matter)

    for path in section_files:
        try:
            content = load_markdown(path)
            parts.append(content)
            parts.append("\n\n---\n\n")
        except FileNotFoundError:
            parts.append(f"<!-- Section file missing: {path} -->\n")

    if back_matter:
        parts.append(back_matter)

    return "\n".join(parts)


def inject_page_numbers(text: str) -> str:
    """Replace ---PAGE_BREAK--- markers with markdown HR (for DOCX conversion)."""
    return text.replace("---PAGE_BREAK---", "\n---\n")
