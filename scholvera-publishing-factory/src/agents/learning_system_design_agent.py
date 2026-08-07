"""Learning System Design Agent — optimal workbook architecture decision."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import truncate
from .base_agent import BaseAgent


class LearningSystemDesignAgent(BaseAgent):
    name = "LearningSystemDesignAgent"
    prompt_file = "05_learning_system_design_agent.md"

    def execute(
        self,
        exam_name: str,
        research_report: dict,
        syllabus: dict,
        preparation_strategy: dict,
        target_page_count: int = 200,
        **_,
    ) -> AgentResult:
        subjects = [s.get("name", "") for s in syllabus.get("subjects", [])]
        phases = [p.get("phase", "") for p in preparation_strategy.get("recommended_prep_workflow", [])]

        user_prompt = f"""
Design the optimal workbook learning system for:

**Exam Name:** {exam_name}
**Target Page Count:** {target_page_count} pages

**Research Summary:**
- Audience: {research_report.get('buyer_profile', {}).get('audience', '')}
- Market Gap: {research_report.get('market_gap', '')}
- Recommended Product Angle: {research_report.get('recommended_product_angle', '')}

**Exam Subjects ({len(subjects)}):**
{chr(10).join(f'- {s}' for s in subjects)}

**Preparation Workflow Phases:**
{chr(10).join(f'- {p}' for p in phases)}

**Key Preparation Facts:**
- Formula Retention Critical: {preparation_strategy.get('formula_retention_critical', False)}
- Flashcard/Anki Relevant: {preparation_strategy.get('flashcard_anki_relevant', False)}
- Error Tracking Critical: {preparation_strategy.get('error_tracking_critical', False)}
- Mock Test Frequency: {preparation_strategy.get('mock_test_frequency', 'Unknown')}
- Revision Cycles Recommended: {preparation_strategy.get('revision_cycles_recommended', 3)}
- Final Sprint Days: {preparation_strategy.get('final_sprint_days', 30)}

**Common Mistakes to Address:**
{chr(10).join(f'- {m}' for m in preparation_strategy.get('common_mistakes', [])[:5])}

IMPORTANT: Do NOT force the GATE EE workbook format. Design the system specifically for {exam_name}.
Decide which workbook components are genuinely needed vs. generic additions.

Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        files = self._save(
            md, data, "05_learning_system_design.md", "05_learning_system_design.json"
        )
        return self._result("SUCCESS", None, md, data, files)
