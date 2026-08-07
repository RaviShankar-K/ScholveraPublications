"""Final Approval Agent — synthesizes all gates and issues go/no-go recommendation."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import truncate
from ..validators import (
    validate_opportunity, validate_profitability,
    validate_review, validate_compliance,
)
from .base_agent import BaseAgent


class FinalApprovalAgent(BaseAgent):
    name = "FinalApprovalAgent"
    prompt_file = "13_final_approval_agent.md"

    def execute(
        self,
        exam_name: str,
        research_report: dict,
        profitability_report: dict,
        review_report: dict,
        compliance_report: dict,
        listing_assets: dict,
        cover_brief: dict,
        iteration_count: int,
        **_,
    ) -> AgentResult:
        # Run all gate validators
        opp_pass, opp_reason = validate_opportunity(research_report)
        prof_pass, prof_reason = validate_profitability(profitability_report)
        rev_pass, rev_reason = validate_review(review_report)
        comp_pass, comp_reason = validate_compliance(compliance_report)

        all_pass = opp_pass and prof_pass and rev_pass and comp_pass

        gates_summary = {
            "opportunity": {
                "score": research_report.get("opportunity_score", 0),
                "passed": opp_pass,
                "reason": opp_reason,
            },
            "profitability": {
                "passed": prof_pass,
                "profit_per_copy": profitability_report.get("estimated_profit_per_copy", 0),
                "margin_percent": profitability_report.get("estimated_margin_percent", 0),
                "reason": prof_reason,
            },
            "review": {
                "workbook_utility": review_report.get("scores", {}).get("workbook_utility", 0),
                "publishability": review_report.get("scores", {}).get("publishability", 0),
                "commercial_appeal": review_report.get("scores", {}).get("commercial_appeal", 0),
                "passed": rev_pass,
                "reason": rev_reason,
            },
            "compliance": {
                "passed": comp_pass,
                "critical_failures": len(compliance_report.get("critical_failures", [])),
                "reason": comp_reason,
            },
        }

        user_prompt = f"""
Perform final approval review for:

**Exam:** {exam_name}
**Iterations Completed:** {iteration_count}

**Gate Results (pre-computed):**
```json
{json.dumps(gates_summary, indent=2)}
```

**All Gates Passed:** {all_pass}

**Book Title:** {research_report.get('book_title') or profitability_report.get('exam_slug', exam_name)}
**Platform:** {profitability_report.get('platform', 'unknown')}
**Selling Price:** {profitability_report.get('selling_price', 0)} {profitability_report.get('currency', '')}
**Page Count:** {profitability_report.get('page_count', 0)}

**Listing Title:** {listing_assets.get('title', 'Not generated')}
**Compliance Issues Found:** {compliance_report.get('total_failed', 0)}
**Review Strengths:** {review_report.get('strengths', [])[:3]}
**Review Outstanding Issues:** {review_report.get('weaknesses', [])[:3]}

Determine final status:
- READY_FOR_HUMAN_REVIEW (all gates pass)
- NEEDS_REVISION (fixable failures exist)
- REJECTED_FOR_NOW (fundamental issues)

Write human reviewer checklist — specific things the publisher must verify before submitting.
NEVER recommend auto-publishing.

Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)

        # Ensure gate data is in output
        data["gates"] = gates_summary
        data["all_gates_passed"] = all_pass
        if "final_status" not in data:
            data["final_status"] = "READY_FOR_HUMAN_REVIEW" if all_pass else "NEEDS_REVISION"

        files = self._save(md, data, "13_final_approval.md", "13_final_approval.json")
        return self._result("SUCCESS", None, md, data, files)
