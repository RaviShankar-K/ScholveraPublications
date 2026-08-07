"""Tests for compliance validation and manuscript content checks."""

import pytest
from src.validators import (
    check_manuscript_content, check_copyright_completeness, validate_compliance
)


class TestManuscriptContentChecks:
    def test_clean_manuscript_passes(self):
        manuscript = """
# GATE EE 2027

## Section 1: Master Syllabus Dashboard

Track your progress through each subject systematically.

| Subject | Done | Rev 1 | Rev 2 |
|---|---|---|---|
| Engineering Mathematics | [ ] | [ ] | [ ] |

**Published by Scholvera Publications**
"""
        issues = check_manuscript_content(manuscript)
        assert not issues

    def test_detects_placeholder(self):
        manuscript = "Use [SUBJECT NAME] for each subject tracker."
        issues = check_manuscript_content(manuscript)
        assert len(issues) > 0  # some prohibited pattern was detected

    def test_detects_lazy_ellipsis(self):
        # "continue..." is lazy content; bare "..." in TOC is fine
        manuscript = "Continue the table for remaining subjects..."
        issues = check_manuscript_content(manuscript)
        assert issues

    def test_allows_toc_ellipsis(self):
        # TOC dots like "Section 1: Tracker ... 7" must not be flagged
        manuscript = "- **Section 1: Syllabus Tracker** ... 7\n- **Section 2: Answer Lab** ... 23"
        issues = check_manuscript_content(manuscript)
        assert not issues

    def test_detects_external_url(self):
        manuscript = "Visit https://example.com for more information."
        issues = check_manuscript_content(manuscript)
        assert issues

    def test_detects_affiliation_claim(self):
        manuscript = "This workbook is officially affiliated with IIT Bombay."
        issues = check_manuscript_content(manuscript)
        assert issues

    def test_detects_ai_reference(self):
        manuscript = "This content was generated as an AI language model."
        issues = check_manuscript_content(manuscript)
        assert issues


class TestCopyrightCompleteness:
    def test_complete_copyright_passes(self):
        manuscript = """
COPYRIGHT NOTICE
ALL RIGHTS RESERVED
EDUCATIONAL & PERSONAL USE LIMITATION
NO AFFILIATION DISCLAIMER
NO RESULTS GUARANTEE
ACCURACY DISCLAIMER
TRADEMARK NOTICE
"""
        missing = check_copyright_completeness(manuscript)
        assert not missing

    def test_missing_no_affiliation_fails(self):
        manuscript = """
COPYRIGHT NOTICE
ALL RIGHTS RESERVED
EDUCATIONAL
NO RESULTS GUARANTEE
ACCURACY DISCLAIMER
TRADEMARK NOTICE
"""
        missing = check_copyright_completeness(manuscript)
        assert any("affiliation" in m.lower() for m in missing)

    def test_empty_manuscript_missing_all(self):
        missing = check_copyright_completeness("")
        assert len(missing) == 7


class TestComplianceGate:
    def test_pass_no_critical_failures(self):
        report = {"critical_failures": [], "gate_decision": "PASS"}
        passed, _ = validate_compliance(report)
        assert passed

    def test_fail_with_critical_failures(self):
        report = {"critical_failures": ["Missing no affiliation disclaimer"], "gate_decision": "FAIL"}
        passed, _ = validate_compliance(report)
        assert not passed

    def test_gate_decision_ignored_when_no_critical_failures(self):
        # gate_decision from LLM is not used — only critical_failures list matters
        report = {"critical_failures": [], "gate_decision": "FAIL"}
        passed, _ = validate_compliance(report)
        assert passed
