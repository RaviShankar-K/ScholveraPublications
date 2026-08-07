"""Listing Agent — platform-optimized book listing copy."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import truncate
from .base_agent import BaseAgent


class ListingAgent(BaseAgent):
    name = "ListingAgent"
    prompt_file = "12_listing_agent.md"

    def execute(
        self,
        exam_name: str,
        book_title: str,
        book_subtitle: str,
        platform: str,
        target_audience: str,
        manuscript: str,
        research_report: dict,
        **_,
    ) -> AgentResult:
        ms_excerpt = truncate(manuscript, 3000)

        user_prompt = f"""
Generate complete listing assets for:

**Exam:** {exam_name}
**Book Title:** {book_title}
**Book Subtitle:** {book_subtitle}
**Platform:** {platform}
**Target Audience:** {target_audience}

**Market Research:**
- Market Gap: {research_report.get('market_gap', '')}
- Product Angle: {research_report.get('recommended_product_angle', '')}
- Competition Weakness: {research_report.get('competition', {}).get('competitor_weakness', '')}
- Audience Spending Power: {research_report.get('buyer_profile', {}).get('spending_power', '')}

**Platform Limits:**
{f"- Amazon KDP description: max 4000 characters" if platform == "amazon_kdp" else "- Pothi description: max ~1000 characters"}
{f"- Amazon KDP keywords: 7 fields, max 50 chars each" if platform == "amazon_kdp" else "- Pothi: 5-10 relevant keywords"}

**Manuscript Sample (first 3000 chars):**
---
{ms_excerpt}
---

Write compelling, benefit-focused listing copy.
Do NOT claim official affiliation. Do NOT promise specific scores or ranks.

Follow all instructions in your system prompt.
Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)

        # Validate description length
        desc = data.get("description", "")
        limit = 4000 if platform == "amazon_kdp" else 1000
        if len(desc) > limit:
            data["description"] = desc[:limit]
            data["description_char_count"] = limit
            data.setdefault("compliance_notes", []).append(
                f"Description truncated to {limit} chars for {platform}"
            )

        files = self._save(md, data, "12_listing.md", "12_listing.json")
        return self._result("SUCCESS", None, md, data, files)
