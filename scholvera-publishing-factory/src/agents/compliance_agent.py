"""Compliance Agent — platform rules and legal content verification."""

from __future__ import annotations
import json
from ..models import AgentResult
from ..utils import load_platform_rules, truncate
from ..validators import check_manuscript_content, check_copyright_completeness
from .base_agent import BaseAgent


class ComplianceAgent(BaseAgent):
    name = "ComplianceAgent"
    prompt_file = "10_compliance_agent.md"

    def execute(
        self,
        exam_name: str,
        manuscript: str,
        platform: str,
        cover_brief: dict | None = None,
        listing_metadata: dict | None = None,
        **_,
    ) -> AgentResult:
        platform_rules = load_platform_rules()
        plat_rules = platform_rules.get(platform, {})

        # Run local checks first (fast, deterministic)
        content_issues = check_manuscript_content(manuscript)
        copyright_issues = check_copyright_completeness(manuscript)
        local_issues = content_issues + copyright_issues

        ms_excerpt = truncate(manuscript, 4000)

        user_prompt = f"""
Perform a full compliance check for:

**Exam:** {exam_name}
**Platform:** {platform}

**Platform Rules:**
```json
{json.dumps(plat_rules, indent=2)}
```

**Manuscript Excerpt (first 4000 chars):**
---
{ms_excerpt}
---

**Pre-checked Issues (from automated scan):**
{json.dumps(local_issues, indent=2)}

**Cover Brief Available:** {cover_brief is not None}
**Listing Metadata Available:** {listing_metadata is not None}
{f'''**Listing Title:** {listing_metadata.get("title", "")}
**Listing Description Length:** {len(listing_metadata.get("description", ""))} chars''' if listing_metadata else ""}

Run the full compliance checklist from your system prompt.
Flag any critical failures.
Gate: PASS only if zero critical failures and all legal checks passed.

Include both MARKDOWN REPORT and JSON DATA block.
"""
        md, data = self._call_llm(user_prompt)

        # Merge local issues into the LLM result
        existing_issues = data.get("checks", {}).get("content_quality", {}).get("issues", [])
        data.setdefault("checks", {}).setdefault("content_quality", {})
        data["checks"]["content_quality"]["issues"] = list(set(existing_issues + local_issues))
        if local_issues:
            data["critical_failures"] = list(set(data.get("critical_failures", []) + local_issues))
            data["gate_decision"] = "FAIL"

        gate = data.get("gate_decision", "FAIL")
        files = self._save(md, data, "10_compliance_report.md", "10_compliance.json")
        status = "SUCCESS" if gate == "PASS" else "GATE_FAIL"
        return self._result(status, gate, md, data, files)
