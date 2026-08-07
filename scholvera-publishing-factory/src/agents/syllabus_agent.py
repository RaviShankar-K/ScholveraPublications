"""Syllabus Agent — structured syllabus research and organization."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import truncate
from .base_agent import BaseAgent


class SyllabusAgent(BaseAgent):
    name = "SyllabusAgent"
    prompt_file = "03_syllabus_agent.md"

    def execute(self, exam_name: str, research_report: dict, **_) -> AgentResult:
        user_prompt = f"""
Research and structure the complete syllabus for:

**Exam Name:** {exam_name}

**Research Context:**
- Exam Body: {research_report.get('exam_body', 'Unknown')}
- Exam Format: {research_report.get('exam_format', 'Unknown')}
- Annual Candidates: {research_report.get('annual_candidates_estimate', 'Unknown')}
- Buyer Profile: {json.dumps(research_report.get('buyer_profile', {}), indent=2)}

Structure the syllabus as Subject → Topic Group → Subtopics.
Include weightage, difficulty, and frequently tested topics.
Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        files = self._save(md, data, "03_syllabus.md", "03_syllabus.json")
        return self._result("SUCCESS", None, md, data, files)
