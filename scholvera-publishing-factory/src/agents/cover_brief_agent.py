"""Cover Brief Agent — cover design specifications and copy."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import load_platform_rules, compute_spine_width
from .base_agent import BaseAgent


class CoverBriefAgent(BaseAgent):
    name = "CoverBriefAgent"
    prompt_file = "11_cover_brief_agent.md"

    def execute(
        self,
        exam_name: str,
        book_title: str,
        book_subtitle: str,
        platform: str,
        page_count: int,
        trim_size: str,
        interior: str,
        research_report: dict,
        **_,
    ) -> AgentResult:
        platform_rules = load_platform_rules()
        plat_rules = platform_rules.get(platform, {})
        spine_width = compute_spine_width(page_count, platform)

        try:
            w, h = (float(x) for x in trim_size.split("x"))
        except (ValueError, AttributeError):
            w, h = 8.0, 11.0
        bleed = 0.125
        full_cover_width = round(w * 2 + spine_width + bleed * 2, 4)
        full_cover_height = round(h + bleed * 2, 4)

        user_prompt = f"""
Generate the complete cover brief for:

**Exam:** {exam_name}
**Book Title:** {book_title}
**Book Subtitle:** {book_subtitle}
**Platform:** {platform}
**Page Count:** {page_count}
**Trim Size:** {trim_size}
**Interior:** {interior}

**Technical Specs (pre-calculated):**
- Spine Width: {spine_width} inches
- Full Cover Width: {full_cover_width} inches
- Full Cover Height: {full_cover_height} inches
- Bleed: {bleed} inches

**Platform Cover Rules:**
```json
{json.dumps(plat_rules.get('cover', {}), indent=2)}
```

**Buyer Profile:**
{json.dumps(research_report.get('buyer_profile', {}), indent=2)}

**Product Angle:**
{research_report.get('recommended_product_angle', '')}

Write all front cover text, spine text, back cover copy, and design directions.
This exam {"is annual — include year banner strategy" if "gate" in exam_name.lower() or "jee" in exam_name.lower() else "may or may not be annual — assess and advise"}.

Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        # Inject computed specs
        if "technical_specs" in data:
            data["technical_specs"].update({
                "spine_width_inches": spine_width,
                "full_cover_width_inches": full_cover_width,
                "full_cover_height_inches": full_cover_height,
            })
        files = self._save(md, data, "11_cover_brief.md", "11_cover_specs.json")
        return self._result("SUCCESS", None, md, data, files)
