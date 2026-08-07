"""Book Architect Agent — complete book blueprint design."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import load_platform_rules, truncate
from .base_agent import BaseAgent


class BookArchitectAgent(BaseAgent):
    name = "BookArchitectAgent"
    prompt_file = "06_book_architect_agent.md"

    def execute(
        self,
        exam_name: str,
        platform: str,
        learning_system_design: dict,
        syllabus: dict,
        profitability_page_limit: int = 250,
        trim_size: str = "8x11",
        feedback: list[str] | None = None,
        iteration: int = 1,
        **_,
    ) -> AgentResult:
        platform_rules = load_platform_rules()
        plat_info = platform_rules.get(platform, {})

        sections_summary = "\n".join(
            f"  Section {s.get('section_number')}: {s.get('section_name')} "
            f"({s.get('estimated_pages')} pages) — {s.get('section_type')}"
            for s in learning_system_design.get("sections", [])
        )

        feedback_block = ""
        if feedback:
            feedback_block = "\n\n**REVISION FEEDBACK (address these issues):**\n" + "\n".join(
                f"- {f}" for f in feedback
            )

        user_prompt = f"""
Design the complete book blueprint for:

**Exam Name:** {exam_name}
**Platform:** {platform}
**Iteration:** {iteration}
**Page Budget:** {profitability_page_limit} pages maximum
**Trim Size:** {trim_size}

**Recommended Book Type:** {learning_system_design.get('recommended_book_type', '')}
**Book Type Rationale:** {learning_system_design.get('book_type_rationale', '')}

**Sections to Include:**
{sections_summary}

**Total Estimated Pages:** {learning_system_design.get('total_estimated_pages', 200)}

**Subjects in Syllabus:** {[s.get('name') for s in syllabus.get('subjects', [])]}

**Platform Margins:**
{json.dumps(plat_info.get('margins', {}), indent=2)}

**User Journey:**
{learning_system_design.get('user_journey', '')}
{feedback_block}

Design every section, every worksheet, every table. Be specific — the Section Writer must be able
to write content without asking any clarifying questions.

Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        files = self._save(md, data, "06_book_blueprint.md", "06_book_blueprint.json")
        return self._result("SUCCESS", None, md, data, files, iteration=iteration)
