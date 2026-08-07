"""Profitability Agent — print cost and royalty analysis."""

from __future__ import annotations
import json
from ..llm_client import LLMClient
from ..models import AgentResult
from ..utils import load_profitability_rules, load_platform_rules, truncate
from .base_agent import BaseAgent


class ProfitabilityAgent(BaseAgent):
    name = "ProfitabilityAgent"
    prompt_file = "02_profitability_agent.md"

    def execute(
        self,
        exam_name: str,
        country: str,
        platform: str,
        estimated_page_count: int,
        trim_size: str,
        interior: str,
        target_selling_price: float,
        research_report: dict,
        **_,
    ) -> AgentResult:
        profit_rules = load_profitability_rules()
        platform_rules = load_platform_rules()

        user_prompt = f"""
Analyze profitability for the following planned workbook:

**Exam:** {exam_name}
**Country:** {country}
**Platform:** {platform}
**Estimated Page Count:** {estimated_page_count}
**Trim Size:** {trim_size}
**Interior:** {interior}
**Target Selling Price:** {target_selling_price}

**Profitability Rules:**
```json
{json.dumps(profit_rules, indent=2)}
```

**Platform Rules (relevant section):**
```json
{json.dumps(platform_rules.get(platform, {}), indent=2)}
```

**Buyer Profile from Research:**
{json.dumps(research_report.get('buyer_profile', {}), indent=2)}

Produce the complete profitability analysis per your system prompt instructions.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)
        gate = data.get("gate_decision", "FAIL")
        files = self._save(md, data, "02_profitability_report.md", "02_profitability.json")
        status = "SUCCESS" if gate == "PASS" else "GATE_FAIL"
        return self._result(status, gate, md, data, files)
