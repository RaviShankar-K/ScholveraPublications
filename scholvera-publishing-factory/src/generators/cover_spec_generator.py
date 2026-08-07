"""Cover specification generator — produces print-ready cover spec sheets."""

from __future__ import annotations
from ..utils import compute_spine_width, save_markdown, save_json


def generate_cover_spec(
    book_title: str,
    book_subtitle: str,
    exam_name: str,
    platform: str,
    page_count: int,
    trim_size: str,
    year: int,
    output_dir: str,
) -> dict:
    """Generate cover spec JSON and markdown summary."""
    try:
        w, h = (float(x) for x in trim_size.split("x"))
    except (ValueError, AttributeError):
        w, h = 8.0, 11.0

    bleed = 0.125
    spine = compute_spine_width(page_count, platform)
    full_width = round(w * 2 + spine + bleed * 2, 4)
    full_height = round(h + bleed * 2, 4)

    spec = {
        "book_title": book_title,
        "book_subtitle": book_subtitle,
        "exam": exam_name,
        "platform": platform,
        "year": year,
        "page_count": page_count,
        "trim_size": trim_size,
        "spine_width_inches": spine,
        "bleed_inches": bleed,
        "full_cover_width_inches": full_width,
        "full_cover_height_inches": full_height,
        "color_space": "CMYK",
        "format": "PDF",
        "resolution_dpi": 300,
        "barcode_area": "Bottom-right of back cover — minimum 2 × 1.2 inches clear",
        "notes": (
            "Verify all dimensions using the live platform cover calculator before printing. "
            f"{'Pothi.com cover size calculator' if platform == 'pothi' else 'KDP Cover Calculator'}"
        ),
    }

    md = f"""# Cover Specifications — {book_title}

## Technical Specifications

| Parameter | Value |
|---|---|
| Exam | {exam_name} |
| Platform | {platform.upper()} |
| Trim Size | {trim_size} inches |
| Page Count | {page_count} |
| Spine Width | **{spine}** inches |
| Full Cover Width | **{full_width}** inches |
| Full Cover Height | **{full_height}** inches |
| Bleed (all sides) | {bleed} inches |
| Color Space | CMYK |
| Format | PDF |
| Resolution | 300 DPI minimum |

## Barcode Area
Reserve minimum **2 × 1.2 inches** clear at bottom-right of back cover.

## Important Note
> These dimensions are calculated from standard formulas.
> **Always verify using the live {('Pothi.com' if platform == 'pothi' else 'KDP')} cover calculator before submitting.**

## Annual Edition Strategy
If this is an annual edition (e.g., {year}, {year+1}):
- Change only the year on the cover
- Keep spine, back cover, and design elements identical
- Reduces cover redesign cost for each new edition
"""

    return {"spec": spec, "markdown": md}
