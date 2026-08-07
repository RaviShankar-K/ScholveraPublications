"""Review Agent — multi-perspective quality scoring of the manuscript."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import truncate
from .base_agent import BaseAgent

MIN_MANUSCRIPT_CHARS_FOR_REVIEW = 1000


class ReviewAgent(BaseAgent):
    name = "ReviewAgent"
    prompt_file = "09_review_agent.md"

    def execute(
        self,
        exam_name: str,
        manuscript: str,
        book_blueprint: dict,
        learning_system_design: dict,
        profitability_report: dict,
        iteration: int = 1,
        **_,
    ) -> AgentResult:
        # Provide a representative excerpt if manuscript is very large
        ms_excerpt = truncate(manuscript, 6000)

        section_names = [
            f"Section {s.get('section_number')}: {s.get('section_name')}"
            for s in book_blueprint.get("sections", [])
        ]

        user_prompt = f"""
Review the following workbook manuscript for quality and readiness:

**Exam:** {exam_name}
**Review Iteration:** {iteration}
**Book Title:** {book_blueprint.get('book_title', exam_name)}

**Planned Sections ({len(section_names)}):**
{chr(10).join(f'- {s}' for s in section_names)}

**Profitability Context:**
- Selling Price: {profitability_report.get('selling_price', 'Unknown')} {profitability_report.get('currency', '')}
- Page Count: {profitability_report.get('page_count', 'Unknown')}

**Manuscript Excerpt (first 6000 chars):**
---
{ms_excerpt}
---

**Blueprint Unique Differentiators:**
{json.dumps(learning_system_design.get('unique_differentiators', []), indent=2)}

Score the manuscript across all 8 dimensions per your system prompt.
Gate criteria: workbook_utility >= 85, publishability >= 90, commercial_appeal >= 80.
Provide specific, actionable feedback for any dimension that fails.

Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        gate = data.get("gate_decision", "FAIL")
        files = self._save(
            md, data,
            f"09_review_report_iter{iteration}.md",
            f"09_review_iter{iteration}.json",
        )
        # Always save latest as canonical
        files += self._save(md, data, "09_review_report.md", "09_review.json")
        status = "SUCCESS" if gate == "PASS" else "GATE_FAIL"
        return self._result(status, gate, md, data, files, iteration=iteration)
