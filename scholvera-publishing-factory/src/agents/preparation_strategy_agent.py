"""Preparation Strategy Agent — optimal study workflow analysis."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import truncate
from .base_agent import BaseAgent


class PreparationStrategyAgent(BaseAgent):
    name = "PreparationStrategyAgent"
    prompt_file = "04_preparation_strategy_agent.md"

    def execute(
        self, exam_name: str, audience: str, syllabus: dict, **_
    ) -> AgentResult:
        subjects = [s.get("name", "") for s in syllabus.get("subjects", [])]
        user_prompt = f"""
Develop the optimal preparation strategy for:

**Exam Name:** {exam_name}
**Target Audience:** {audience}

**Syllabus Subjects ({len(subjects)} total):**
{chr(10).join(f'- {s}' for s in subjects)}

**Full Syllabus Summary:**
- Total Subjects: {syllabus.get('total_subjects', 'Unknown')}
- Total Marks: {syllabus.get('total_marks', 'Unknown')}
- Note: {syllabus.get('syllabus_note', '')}

Analyze how successful candidates prepare for this exam.
Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        files = self._save(md, data, "04_preparation_strategy.md", "04_preparation_strategy.json")
        return self._result("SUCCESS", None, md, data, files)
