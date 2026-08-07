"""Tests for profitability validation logic.

Thresholds are loaded from config/settings.yaml at import time.
Current values: opportunity=50, workbook_utility=75, publishability=80, commercial=80.
gate_decision from LLM output is intentionally ignored — Python thresholds are authoritative.
"""

import pytest
from src.validators import (
    validate_profitability, validate_opportunity, validate_review,
    OPPORTUNITY_MIN, WORKBOOK_UTILITY_MIN, PUBLISHABILITY_MIN, COMMERCIAL_APPEAL_MIN,
)


class TestOpportunityGate:
    def test_pass_at_threshold(self):
        report = {"opportunity_score": OPPORTUNITY_MIN}
        passed, _ = validate_opportunity(report)
        assert passed

    def test_pass_above_threshold(self):
        report = {"opportunity_score": OPPORTUNITY_MIN + 20}
        passed, _ = validate_opportunity(report)
        assert passed

    def test_fail_one_below_threshold(self):
        report = {"opportunity_score": OPPORTUNITY_MIN - 1}
        passed, _ = validate_opportunity(report)
        assert not passed

    def test_fail_at_0(self):
        report = {"opportunity_score": 0}
        passed, _ = validate_opportunity(report)
        assert not passed

    def test_gate_decision_ignored(self):
        # LLM may set gate_decision FAIL on a passing score — Python threshold wins
        report = {"opportunity_score": OPPORTUNITY_MIN + 10, "gate_decision": "FAIL"}
        passed, _ = validate_opportunity(report)
        assert passed


class TestProfitabilityGate:
    def _make_report(self, profit, margin, realistic=True):
        return {
            "is_profitable": profit > 0,
            "estimated_profit_per_copy": profit,
            "estimated_margin_percent": margin,
            "price_is_realistic_for_audience": realistic,
        }

    def test_pass_pothi(self):
        report = self._make_report(200, 35, True)
        passed, _ = validate_profitability(report)
        assert passed

    def test_fail_low_margin(self):
        report = self._make_report(150, 25, True)
        passed, _ = validate_profitability(report)
        assert not passed

    def test_fail_not_realistic(self):
        report = self._make_report(200, 35, False)
        passed, _ = validate_profitability(report)
        assert not passed

    def test_fail_not_profitable(self):
        report = self._make_report(0, 35, True)
        passed, _ = validate_profitability(report)
        assert not passed

    def test_gate_decision_ignored(self):
        # gate_decision FAIL should not block a numerically passing report
        report = {**self._make_report(200, 35, True), "gate_decision": "FAIL"}
        passed, _ = validate_profitability(report)
        assert passed


class TestReviewGate:
    def _make_scores(self, utility, publishability, commercial):
        return {
            "scores": {
                "student_value": 85,
                "workbook_utility": utility,
                "commercial_appeal": commercial,
                "content_completeness": 88,
                "usability": 88,
                "design_consistency": 87,
                "publishability": publishability,
                "differentiation": 82,
            },
        }

    def test_pass_all_above_threshold(self):
        report = self._make_scores(
            WORKBOOK_UTILITY_MIN + 5,
            PUBLISHABILITY_MIN + 5,
            COMMERCIAL_APPEAL_MIN + 5,
        )
        passed, _ = validate_review(report)
        assert passed

    def test_fail_low_utility(self):
        report = self._make_scores(WORKBOOK_UTILITY_MIN - 1, PUBLISHABILITY_MIN + 5, COMMERCIAL_APPEAL_MIN + 5)
        passed, _ = validate_review(report)
        assert not passed

    def test_fail_low_publishability(self):
        report = self._make_scores(WORKBOOK_UTILITY_MIN + 5, PUBLISHABILITY_MIN - 1, COMMERCIAL_APPEAL_MIN + 5)
        passed, _ = validate_review(report)
        assert not passed

    def test_fail_low_commercial(self):
        report = self._make_scores(WORKBOOK_UTILITY_MIN + 5, PUBLISHABILITY_MIN + 5, COMMERCIAL_APPEAL_MIN - 1)
        passed, _ = validate_review(report)
        assert not passed

    def test_fail_all_at_threshold_minus_one(self):
        report = self._make_scores(
            WORKBOOK_UTILITY_MIN - 1,
            PUBLISHABILITY_MIN - 1,
            COMMERCIAL_APPEAL_MIN - 1,
        )
        passed, _ = validate_review(report)
        assert not passed

    def test_gate_decision_ignored(self):
        report = {
            **self._make_scores(
                WORKBOOK_UTILITY_MIN + 5,
                PUBLISHABILITY_MIN + 5,
                COMMERCIAL_APPEAL_MIN + 5,
            ),
            "gate_decision": "FAIL",
        }
        passed, _ = validate_review(report)
        assert passed
