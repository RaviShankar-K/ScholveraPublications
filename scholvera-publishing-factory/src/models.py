"""Pydantic data models for the Scholvera Publishing Factory pipeline."""

from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel, Field


# ── CLI / Pipeline Input ──────────────────────────────────────────────────────

class ExamConfig(BaseModel):
    exam_name: str
    country: str
    audience: str
    platform: str = "auto"              # auto | pothi | amazon_kdp
    trim_size: str = "auto"
    interior: str = "black-white"
    target_page_count: int = 200
    max_review_iterations: int = 5
    publishing_region: str = ""

    @property
    def resolved_platform(self) -> str:
        if self.platform != "auto":
            return self.platform
        india_keywords = ["india", "indian", "gate", "upsc", "jee", "cat", "iit", "iim"]
        combined = (self.exam_name + self.country).lower()
        if any(k in combined for k in india_keywords):
            return "pothi"
        return "amazon_kdp"

    @property
    def currency(self) -> str:
        return "INR" if self.resolved_platform == "pothi" else "USD"


# ── Agent Results ─────────────────────────────────────────────────────────────

class AgentResult(BaseModel):
    agent_name: str
    exam_slug: str
    status: str                          # SUCCESS | FAIL | GATE_FAIL | ERROR
    gate_decision: Optional[str] = None  # PASS | FAIL | None
    markdown_output: str = ""
    json_output: dict[str, Any] = Field(default_factory=dict)
    output_files: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    iteration: int = 1


# ── Research ──────────────────────────────────────────────────────────────────

class BuyerProfile(BaseModel):
    audience: str
    age_range: str
    spending_power: str
    price_sensitivity: str
    preferred_format: str


class Competition(BaseModel):
    intensity: str
    existing_workbooks: bool
    competitor_weakness: str
    price_range: str


class WorkbookSuitability(BaseModel):
    suitable: bool
    rationale: str
    ideal_format: str


class ResearchReport(BaseModel):
    exam_name: str
    exam_slug: str
    country: str
    exam_body: str
    exam_frequency: str
    typical_prep_months: int
    exam_format: str
    annual_candidates_estimate: str
    market_growth: str
    buyer_profile: BuyerProfile
    competition: Competition
    workbook_suitability: WorkbookSuitability
    market_gap: str
    recommended_product_angle: str
    opportunity_score: int
    opportunity_rationale: str
    gate_decision: str
    gate_reason: str


# ── Profitability ─────────────────────────────────────────────────────────────

class SensitivityScenario(BaseModel):
    profit_per_copy: float
    margin_percent: float
    still_viable: bool


class ProfitabilityReport(BaseModel):
    exam_slug: str
    platform: str
    currency: str
    page_count: int
    trim_size: str
    interior: str
    selling_price: float
    estimated_print_cost: float
    estimated_distribution_or_platform_fee: float
    estimated_profit_per_copy: float
    estimated_margin_percent: float
    minimum_required_profit: float
    minimum_required_margin: float
    is_profitable: bool
    price_is_realistic_for_audience: bool
    sensitivity: dict[str, SensitivityScenario]
    recommendation: str
    warnings: list[str]
    gate_decision: str
    gate_reason: str


# ── Syllabus ──────────────────────────────────────────────────────────────────

class TopicGroup(BaseModel):
    name: str
    subtopics: list[str]


class Subject(BaseModel):
    name: str
    weightage_marks: Optional[float] = None
    weightage_percent: Optional[float] = None
    difficulty: str
    question_count_estimate: Optional[int] = None
    groups: list[TopicGroup]
    cross_subject_links: list[str] = Field(default_factory=list)
    frequently_tested: list[str] = Field(default_factory=list)
    common_traps: list[str] = Field(default_factory=list)


class SyllabusReport(BaseModel):
    exam_slug: str
    total_subjects: int
    total_marks: Optional[int] = None
    syllabus_note: str
    subjects: list[Subject]


# ── Preparation Strategy ──────────────────────────────────────────────────────

class PrepPhase(BaseModel):
    phase: str
    duration: str
    primary_activities: list[str]
    key_tools_needed: list[str]
    success_metrics: list[str]


class PreparationStrategy(BaseModel):
    exam_slug: str
    recommended_prep_workflow: list[PrepPhase]
    revision_cycles_recommended: int
    practice_type_priority: list[str]
    formula_retention_critical: bool
    flashcard_anki_relevant: bool
    error_tracking_critical: bool
    mock_test_frequency: str
    final_sprint_days: int
    common_mistakes: list[str]
    top_scorer_habits: list[str]
    exam_specific_insights: list[str]


# ── Learning System Design ────────────────────────────────────────────────────

class SectionDesign(BaseModel):
    section_number: int
    section_name: str
    section_type: str
    rationale: str
    importance_score: int
    estimated_pages: int
    must_have: bool
    worksheets: list[str]


class ExcludedComponent(BaseModel):
    component: str
    reason: str


class CustomSection(BaseModel):
    name: str
    reason: str
    description: str


class LearningSystemDesign(BaseModel):
    exam_slug: str
    recommended_book_type: str
    book_type_rationale: str
    user_journey: str
    sections: list[SectionDesign]
    excluded_components: list[ExcludedComponent]
    total_estimated_pages: int
    unique_differentiators: list[str]
    custom_sections: list[CustomSection] = Field(default_factory=list)


# ── Book Blueprint ────────────────────────────────────────────────────────────

class Worksheet(BaseModel):
    name: str
    purpose: str
    format: str
    columns: list[str] = Field(default_factory=list)
    rows: int = 0
    repeat: int = 1
    special_features: list[str] = Field(default_factory=list)


class SectionBlueprint(BaseModel):
    section_number: str
    section_name: str
    section_purpose: str
    page_start: int
    page_count: int
    worksheets: list[Worksheet]


class BookBlueprint(BaseModel):
    exam_slug: str
    book_title: str
    book_subtitle: str
    total_planned_pages: int
    trim_size: str
    front_matter: dict[str, str]
    sections: list[SectionBlueprint]
    back_matter: dict[str, str]
    revision_notes: str = ""


# ── Review ────────────────────────────────────────────────────────────────────

class ReviewScores(BaseModel):
    student_value: int
    workbook_utility: int
    commercial_appeal: int
    content_completeness: int
    usability: int
    design_consistency: int
    publishability: int
    differentiation: int

    @property
    def overall(self) -> float:
        vals = [self.student_value, self.workbook_utility, self.commercial_appeal,
                self.content_completeness, self.usability, self.design_consistency,
                self.publishability, self.differentiation]
        return sum(vals) / len(vals)


class ReviewReport(BaseModel):
    exam_slug: str
    iteration: int
    scores: ReviewScores
    overall_score: float
    gate_decision: str
    gate_reason: str
    strengths: list[str]
    weaknesses: list[str]
    feedback_for_book_architect: list[str]
    feedback_for_section_writer: list[str]
    feedback_for_manuscript_assembler: list[str]
    critical_issues: list[str]
    priority_fixes: list[str]


# ── Compliance ────────────────────────────────────────────────────────────────

class ComplianceCategory(BaseModel):
    passed: int
    failed: int
    issues: list[str]


class ComplianceReport(BaseModel):
    exam_slug: str
    platform: str
    checks: dict[str, ComplianceCategory]
    total_checks: int
    total_passed: int
    total_failed: int
    critical_failures: list[str]
    warnings: list[str]
    gate_decision: str
    gate_reason: str
    remediation_required: list[str]


# ── Cover Brief ───────────────────────────────────────────────────────────────

class CoverBrief(BaseModel):
    exam_slug: str
    platform: str
    book_title: str
    book_subtitle: str
    front_cover: dict[str, Any]
    spine: dict[str, Any]
    back_cover: dict[str, Any]
    design_direction: dict[str, str]
    technical_specs: dict[str, Any]
    annual_edition_strategy: Optional[str] = None


# ── Listing ───────────────────────────────────────────────────────────────────

class ListingAssets(BaseModel):
    exam_slug: str
    platform: str
    title: str
    subtitle: str
    description: str
    description_char_count: int
    keywords: list[str]
    categories: list[str]
    editorial_description: str
    back_cover_copy: str
    target_audience: str
    positioning_statement: str
    price_recommendation: str
    compliance_notes: list[str]


# ── Final Approval ────────────────────────────────────────────────────────────

class GateResult(BaseModel):
    passed: bool
    score: Optional[float] = None
    detail: Optional[str] = None


class FinalApproval(BaseModel):
    exam_slug: str
    book_title: str
    final_status: str         # READY_FOR_HUMAN_REVIEW | NEEDS_REVISION | REJECTED_FOR_NOW
    status_reason: str
    gates: dict[str, Any]
    all_gates_passed: bool
    iterations_taken: int
    strengths: list[str]
    outstanding_issues: list[str]
    human_reviewer_checklist: list[str]
    recommended_next_steps: list[str]
    estimated_time_to_market: str
    publishing_notes: str


# ── Portfolio ─────────────────────────────────────────────────────────────────

class BookRecommendation(BaseModel):
    rank: int
    exam_name: str
    exam_slug: str
    country: str
    platform: str
    rationale: str
    search_demand: str
    competition: str
    content_reuse_potential: str
    estimated_royalty_per_copy: str
    estimated_production_weeks: int
    strategic_priority: int


class PortfolioReport(BaseModel):
    portfolio_date: str
    current_portfolio_size: int
    current_books: list[str]
    recommendations: list[BookRecommendation]
    annual_refresh_schedule: list[dict[str, Any]]
    platform_balance: dict[str, Any]
    twelve_month_roadmap: list[dict[str, Any]]


# ── Pipeline State ────────────────────────────────────────────────────────────

class PipelineState(BaseModel):
    exam_config: ExamConfig
    exam_slug: str = ""
    output_dir: str = ""
    current_iteration: int = 1
    completed_agents: list[str] = Field(default_factory=list)
    failed_agents: list[str] = Field(default_factory=list)
    research: Optional[ResearchReport] = None
    profitability: Optional[ProfitabilityReport] = None
    syllabus: Optional[SyllabusReport] = None
    preparation_strategy: Optional[PreparationStrategy] = None
    learning_system_design: Optional[LearningSystemDesign] = None
    book_blueprint: Optional[BookBlueprint] = None
    section_files: list[str] = Field(default_factory=list)
    manuscript_path: Optional[str] = None
    review: Optional[ReviewReport] = None
    compliance: Optional[ComplianceReport] = None
    cover_brief: Optional[CoverBrief] = None
    listing: Optional[ListingAssets] = None
    final_approval: Optional[FinalApproval] = None
    pipeline_status: str = "RUNNING"   # RUNNING | GATE_FAILED | COMPLETE | ERROR
    gate_failed_at: Optional[str] = None
