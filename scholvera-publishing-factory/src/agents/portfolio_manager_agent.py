"""Portfolio Manager Agent — strategic next-book recommendations."""

from __future__ import annotations
import json
from pathlib import Path
from ..models import AgentResult
from ..utils import ensure_dir, save_markdown, save_json, load_json, current_year
from .base_agent import BaseAgent


class PortfolioManagerAgent(BaseAgent):
    name = "PortfolioManagerAgent"
    prompt_file = "14_portfolio_manager_agent.md"

    def execute(
        self,
        completed_books: list[dict] | None = None,
        market_research: list[dict] | None = None,
        profitability_reports: list[dict] | None = None,
        base_output_dir: str = "outputs",
        **_,
    ) -> AgentResult:
        completed_books = completed_books or self._discover_completed_books(base_output_dir)
        market_research = market_research or []
        profitability_reports = profitability_reports or []

        portfolio_dir = ensure_dir(Path(base_output_dir) / "portfolio")

        user_prompt = f"""
Analyze the current Scholvera Publications portfolio and recommend next books:

**Current Portfolio ({len(completed_books)} books):**
{json.dumps(completed_books, indent=2)}

**Market Research Available:**
{json.dumps(market_research[:3] if market_research else ["No research available yet"], indent=2)}

**Profitability Data:**
{json.dumps(profitability_reports[:3] if profitability_reports else ["No profitability data yet"], indent=2)}

**Current Year:** {current_year()}

Recommend the next 10 exam workbooks to build, considering:
- Search demand and competition
- Content reuse from existing portfolio
- Annual edition refresh opportunities
- Platform diversification (Pothi vs KDP)
- Audience and brand fit

Also produce a 12-month publishing roadmap.

Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)

        md_path = portfolio_dir / "next_opportunities.md"
        json_path = portfolio_dir / "next_opportunities.json"
        save_markdown(md, md_path)
        save_json(data, json_path)

        return self._result("SUCCESS", None, md, data, [str(md_path), str(json_path)])

    def _discover_completed_books(self, base_output_dir: str) -> list[dict]:
        """Scan outputs directory for completed books (those with final_approval.json)."""
        books = []
        outputs = Path(base_output_dir)
        if not outputs.exists():
            return books
        for exam_dir in outputs.iterdir():
            if not exam_dir.is_dir() or exam_dir.name == "portfolio":
                continue
            approval_file = exam_dir / "13_final_approval.json"
            if approval_file.exists():
                try:
                    data = load_json(approval_file)
                    books.append({
                        "exam_slug": exam_dir.name,
                        "book_title": data.get("book_title", exam_dir.name),
                        "final_status": data.get("final_status", "UNKNOWN"),
                        "platform": data.get("gates", {}).get("profitability", {}).get("platform", "unknown"),
                    })
                except Exception:
                    books.append({"exam_slug": exam_dir.name})
        return books
