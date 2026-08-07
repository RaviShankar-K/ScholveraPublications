"""Tests for pipeline orchestration logic."""

import pytest
from src.models import ExamConfig
from src.utils import slugify, detect_platform, compute_spine_width, estimate_print_cost


class TestExamConfig:
    def test_auto_platform_india(self):
        cfg = ExamConfig(exam_name="GATE EE", country="India", audience="students")
        assert cfg.resolved_platform == "pothi"

    def test_auto_platform_us(self):
        cfg = ExamConfig(exam_name="CFA Level I", country="US", audience="finance students")
        assert cfg.resolved_platform == "amazon_kdp"

    def test_explicit_platform_override(self):
        cfg = ExamConfig(exam_name="GATE EE", country="India", audience="students", platform="amazon_kdp")
        assert cfg.resolved_platform == "amazon_kdp"

    def test_currency_pothi(self):
        cfg = ExamConfig(exam_name="GATE EE", country="India", audience="students")
        assert cfg.currency == "INR"

    def test_currency_kdp(self):
        cfg = ExamConfig(exam_name="CFA Level I", country="US", audience="students")
        assert cfg.currency == "USD"


class TestUtils:
    def test_slugify_basic(self):
        assert slugify("GATE EE 2027") == "gate_ee_2027"

    def test_slugify_special_chars(self):
        assert slugify("CFA Level I (Finance)") == "cfa_level_i_finance"

    def test_slugify_spaces(self):
        assert slugify("USMLE Step 1") == "usmle_step_1"

    def test_detect_platform_gate(self):
        assert detect_platform("GATE EE", "India") == "pothi"

    def test_detect_platform_upsc(self):
        assert detect_platform("UPSC CSE", "India") == "pothi"

    def test_detect_platform_cfa(self):
        assert detect_platform("CFA Level I", "United States") == "amazon_kdp"

    def test_detect_platform_usmle(self):
        assert detect_platform("USMLE Step 1", "US") == "amazon_kdp"

    def test_spine_width_pothi(self):
        # 200 pages × 0.002252 = 0.4504
        spine = compute_spine_width(200, "pothi")
        assert abs(spine - 0.4504) < 0.001

    def test_spine_width_kdp(self):
        # 200 / 444 ≈ 0.4505
        spine = compute_spine_width(200, "amazon_kdp")
        assert abs(spine - 200 / 444) < 0.001

    def test_estimate_print_cost_pothi_bw(self):
        rules = {
            "india_pothi": {
                "print_cost_estimate": {
                    "bw_base_cost": 60,
                    "bw_per_page_rate": 0.85,
                }
            }
        }
        cost = estimate_print_cost(200, "pothi", "black-white", rules)
        assert cost == 60 + 200 * 0.85

    def test_estimate_print_cost_kdp_bw(self):
        rules = {
            "global_kdp": {
                "print_cost_estimate": {
                    "us_bw_fixed": 0.85,
                    "us_bw_per_page": 0.012,
                }
            }
        }
        cost = estimate_print_cost(200, "amazon_kdp", "black-white", rules)
        assert abs(cost - (0.85 + 200 * 0.012)) < 0.01
