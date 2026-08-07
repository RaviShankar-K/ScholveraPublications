"""Exam Research Agent — market research and opportunity scoring."""

from __future__ import annotations
from ..llm_client import LLMClient
from ..models import AgentResult
from ..utils import truncate
from .base_agent import BaseAgent


class ExamResearchAgent(BaseAgent):
    name = "ExamResearchAgent"
    prompt_file = "01_exam_research_agent.md"

    def execute(
        self,
        exam_name: str,
        country: str,
        audience: str,
        publishing_region: str = "",
        **_,
    ) -> AgentResult:
        user_prompt = f"""
Research the following exam for Scholvera Publications:

**Exam Name:** {exam_name}
**Target Country:** {country}
**Target Audience:** {audience}
**Publishing Region:** {publishing_region or country}

Produce a complete market research report following all instructions in your system prompt.
Include both the MARKDOWN REPORT and the JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)

        gate = data.get("gate_decision", "FAIL")
        files = self._save(md, data, "01_research_report.md", "01_research.json")

        status = "SUCCESS" if gate == "PASS" else "GATE_FAIL"
        return self._result(status, gate, md, data, files)
