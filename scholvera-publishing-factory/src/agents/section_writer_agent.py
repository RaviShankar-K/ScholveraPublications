"""Section Writer Agent — writes actual workbook section content."""

from __future__ import annotations
import json
from pathlib import Path
from ..models import AgentResult
from ..utils import ensure_dir, save_markdown
from .base_agent import BaseAgent


class SectionWriterAgent(BaseAgent):
    name = "SectionWriterAgent"
    prompt_file = "07_section_writer_agent.md"

    def execute(
        self,
        exam_name: str,
        book_blueprint: dict,
        syllabus: dict,
        learning_system_design: dict,
        feedback: list[str] | None = None,
        iteration: int = 1,
        **_,
    ) -> AgentResult:
        sections_dir = ensure_dir(self.output_dir / "sections")
        sections = book_blueprint.get("sections", [])

        feedback_block = ""
        if feedback:
            feedback_block = (
                "\n\n**REVISION FEEDBACK (address these specifically):**\n"
                + "\n".join(f"- {f}" for f in feedback)
            )

        subjects_text = "\n".join(
            f"  - {s.get('name', '')}: {[g.get('name') for g in s.get('groups', [])]}"
            for s in syllabus.get("subjects", [])
        )

        # Build every section prompt upfront so they can be submitted as one batch
        requests: list[tuple[str, str]] = []
        for section in sections:
            sec_num = section.get("section_number", "?")
            sec_name = section.get("section_name", "Section")
            worksheets = section.get("worksheets", [])

            user_prompt = f"""
Write the complete content for this workbook section:

**Exam:** {exam_name}
**Section Number:** {sec_num}
**Section Name:** {sec_name}
**Section Purpose:** {section.get('section_purpose', '')}
**Page Count Allocated:** {section.get('page_count', 10)} pages
**Iteration:** {iteration}

**Worksheets to Write:**
{json.dumps(worksheets, indent=2)}

**Syllabus Subjects (use REAL subject names, NOT placeholders):**
{subjects_text}

**User Journey Context:**
{learning_system_design.get('user_journey', '')}
{feedback_block}

CRITICAL RULES:
- Write ALL content completely — no "repeat this", no "...", no "[SUBJECT]" placeholders
- Use actual subject names from the syllabus above
- Every table must be fully written out
- Professional workbook language throughout
- Follow all quality rules in your system prompt
"""
            requests.append((self.system_prompt, user_prompt))

        # Submit all sections as a single Batch API call (Anthropic) or sequential (OpenAI)
        responses = self.llm.complete_batch(requests)

        # Persist each section file in received order
        all_section_files: list[str] = []
        all_markdown_parts: list[str] = []
        for section, raw in zip(sections, responses):
            sec_num = section.get("section_number", "?")
            sec_name = section.get("section_name", "Section")
            safe_name = (
                str(sec_num).zfill(2)
                + "_"
                + sec_name.lower().replace(" ", "_").replace("/", "_")
            )
            section_file = sections_dir / f"{safe_name}.md"
            save_markdown(raw, section_file)
            all_section_files.append(str(section_file))
            all_markdown_parts.append(raw)

        combined = "\n\n---\n\n".join(all_markdown_parts)
        return self._result(
            "SUCCESS", None, combined, {"section_files": all_section_files},
            all_section_files, iteration=iteration,
        )
