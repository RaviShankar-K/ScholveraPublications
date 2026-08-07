"""Gate validators for the Scholvera Publishing Factory pipeline."""

from __future__ import annotations
from typing import Any

from .models import (
    ResearchReport, ProfitabilityReport, ReviewReport, ComplianceReport
)


# ── Gate Thresholds (loaded from config/settings.yaml, with hardcoded fallbacks) ─

def _load_thresholds() -> dict:
    try:
        import yaml
        with open("config/settings.yaml") as f:
            cfg = yaml.safe_load(f)
        return cfg.get("quality_gates", {})
    except Exception:
        return {}

_t = _load_thresholds()
OPPORTUNITY_MIN      = _t.get("min_opportunity_score", 75)
WORKBOOK_UTILITY_MIN = _t.get("min_workbook_utility",  85)
PUBLISHABILITY_MIN   = _t.get("min_publishability",    90)
COMMERCIAL_APPEAL_MIN = _t.get("min_commercial_appeal", 80)
MARGIN_MIN           = float(_t.get("min_margin_percent", 30))


# ── Individual Gate Validators ────────────────────────────────────────────────

def validate_opportunity(report: ResearchReport | dict[str, Any]) -> tuple[bool, str]:
    # Use the numeric score against the Python threshold — the LLM's gate_decision
    # reflects the threshold baked into its prompt and must not override settings.yaml.
    score = report.get("opportunity_score", 0) if isinstance(report, dict) else report.opportunity_score
    if score >= OPPORTUNITY_MIN:
        return True, f"Opportunity score {score}/100 ≥ {OPPORTUNITY_MIN}"
    return False, f"Opportunity score {score}/100 < {OPPORTUNITY_MIN} (threshold)"


def validate_profitability(report: ProfitabilityReport | dict[str, Any]) -> tuple[bool, str]:
    if isinstance(report, dict):
        is_profitable = report.get("is_profitable", False)
        margin = report.get("estimated_margin_percent", 0)
        realistic = report.get("price_is_realistic_for_audience", False)
    else:
        is_profitable = report.is_profitable
        margin = report.estimated_margin_percent
        realistic = report.price_is_realistic_for_audience

    if is_profitable and margin >= MARGIN_MIN and realistic:
        return True, f"Profitable — margin {margin:.1f}% ≥ {MARGIN_MIN}%"
    reasons = []
    if not is_profitable:
        reasons.append("profit below minimum")
    if margin < MARGIN_MIN:
        reasons.append(f"margin {margin:.1f}% < {MARGIN_MIN}%")
    if not realistic:
        reasons.append("price not realistic for audience")
    return False, "; ".join(reasons)


def validate_review(report: ReviewReport | dict[str, Any]) -> tuple[bool, str]:
    if isinstance(report, dict):
        scores = report.get("scores", {})
        utility = scores.get("workbook_utility", 0)
        publishability = scores.get("publishability", 0)
        commercial = scores.get("commercial_appeal", 0)
    else:
        utility = report.scores.workbook_utility
        publishability = report.scores.publishability
        commercial = report.scores.commercial_appeal

    if (utility >= WORKBOOK_UTILITY_MIN
            and publishability >= PUBLISHABILITY_MIN
            and commercial >= COMMERCIAL_APPEAL_MIN):
        return True, (f"Review PASS — utility {utility}, "
                      f"publishability {publishability}, commercial {commercial}")
    reasons = []
    if utility < WORKBOOK_UTILITY_MIN:
        reasons.append(f"utility {utility} < {WORKBOOK_UTILITY_MIN}")
    if publishability < PUBLISHABILITY_MIN:
        reasons.append(f"publishability {publishability} < {PUBLISHABILITY_MIN}")
    if commercial < COMMERCIAL_APPEAL_MIN:
        reasons.append(f"commercial {commercial} < {COMMERCIAL_APPEAL_MIN}")
    return False, "; ".join(reasons)


def validate_compliance(report: ComplianceReport | dict[str, Any]) -> tuple[bool, str]:
    critical = report.get("critical_failures", []) if isinstance(report, dict) else report.critical_failures
    if not critical:
        return True, "Compliance PASS — no critical failures"
    return False, f"{len(critical)} critical failure(s): {'; '.join(critical[:2])}"


# ── Manuscript Content Checks ─────────────────────────────────────────────────

PROHIBITED_PATTERNS = [
    r"repeat this (table|page|section|worksheet)",
    r"continue similarly",
    r"\[SUBJECT( NAME)?\]",
    r"\[INSERT",
    r"\bplaceholder\b",
    r"\.\.\.(\s*\n|\s*$)",  # ellipsis at end of line signals lazy continuation; TOC "... 7" is not matched
    r"as an ai\b",
    r"as a language model",
    r"\bchatgpt\b",
    # Note: "claude" and "anthropic" are excluded from auto-check
    # because they can appear legitimately in legal disclaimers.
    # ComplianceAgent (LLM) handles nuanced checks.
    r"https?://(?!scholvera)",  # block external URLs but not own brand
    r"www\.",
]

AFFILIATION_PATTERNS = [
    r"officially (affiliated|endorsed|sponsored|partnered)",
    r"endorsed by.*iit",
    r"endorsed by.*iim",
    r"endorsed by.*usmle",
    r"endorsed by.*cfa institute",
    r"officially approved",
]


def check_manuscript_content(manuscript: str) -> list[str]:
    """Return list of content issues found in the manuscript."""
    import re
    issues = []

    for pattern in PROHIBITED_PATTERNS:
        if re.search(pattern, manuscript, re.IGNORECASE):
            issues.append(f"Found prohibited pattern: '{pattern}'")

    for pattern in AFFILIATION_PATTERNS:
        if re.search(pattern, manuscript, re.IGNORECASE):
            issues.append(f"Found affiliation claim: '{pattern}'")

    return issues


def check_copyright_completeness(manuscript: str) -> list[str]:
    """Verify all 7 required copyright sections are present."""
    required = [
        "copyright notice",
        "all rights reserved",
        "educational",
        "no affiliation",
        "no results guarantee",
        "accuracy disclaimer",
        "trademark notice",
    ]
    lower = manuscript.lower()
    missing = [r for r in required if r not in lower]
    return [f"Missing copyright section: '{m}'" for m in missing]
