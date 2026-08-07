"""
Main pipeline orchestrator for the Scholvera Publishing Factory.

Executes all 14 agents in sequence with gate checks and feedback loops.
Maximum 5 review iterations before marking as REJECTED_FOR_NOW.

Pipeline flow:
  1. ExamResearchAgent     → GATE (opportunity_score >= 75)
  2. ProfitabilityAgent    → GATE (margin >= 30%, profit viable)
  3. SyllabusAgent
  4. PreparationStrategyAgent
  5. LearningSystemDesignAgent
  6. BookArchitectAgent
  7. SectionWriterAgent
  8. ManuscriptAssemblerAgent
  9. ReviewAgent           → GATE (utility >= 85, publishability >= 90, commercial >= 80)
     ↑____feedback loop (max 5 iterations)____↑
  10. ComplianceAgent      → GATE (no critical failures)
  11. CoverBriefAgent
  12. ListingAgent
  13. FinalApprovalAgent
  14. [Optional] PortfolioManagerAgent
"""

from __future__ import annotations
import json
import traceback
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.rule import Rule

from .llm_client import LLMClient
from .models import ExamConfig, PipelineState
from .utils import (
    slugify, output_path, save_json, save_markdown,
    load_settings, load_profitability_rules, detect_platform,
    print_banner, print_step, print_gate, print_section_header,
    now_str, current_year, estimate_print_cost,
)
from .validators import (
    validate_opportunity, validate_profitability,
    validate_review, validate_compliance,
)
from .agents.exam_research_agent import ExamResearchAgent
from .agents.profitability_agent import ProfitabilityAgent
from .agents.syllabus_agent import SyllabusAgent
from .agents.preparation_strategy_agent import PreparationStrategyAgent
from .agents.learning_system_design_agent import LearningSystemDesignAgent
from .agents.book_architect_agent import BookArchitectAgent
from .agents.section_writer_agent import SectionWriterAgent
from .agents.manuscript_assembler_agent import ManuscriptAssemblerAgent
from .agents.review_agent import ReviewAgent
from .agents.compliance_agent import ComplianceAgent
from .agents.cover_brief_agent import CoverBriefAgent
from .agents.listing_agent import ListingAgent
from .agents.final_approval_agent import FinalApprovalAgent
from .agents.portfolio_manager_agent import PortfolioManagerAgent

console = Console()


class Pipeline:
    """Orchestrates the full book production pipeline."""

    def __init__(self, config: ExamConfig, settings: dict[str, Any] | None = None):
        self.config = config
        self.settings = settings or load_settings()
        self.llm = LLMClient(self.settings)
        self.exam_slug = slugify(config.exam_name)
        self.platform = config.resolved_platform
        self.base_output = self.settings.get("pipeline", {}).get("output_dir", "outputs")
        self.out_dir = output_path(self.exam_slug, self.base_output)
        self.state = PipelineState(
            exam_config=config,
            exam_slug=self.exam_slug,
            output_dir=str(self.out_dir),
        )
        self._trim_size = config.trim_size if config.trim_size != "auto" else self._default_trim()

    def _default_trim(self) -> str:
        return "8x11" if self.platform == "pothi" else "8.5x11"

    def _agent(self, cls):
        return cls(self.llm, self.exam_slug, self.base_output)

    # ── Phase 1: Research ─────────────────────────────────────────────────────

    def run_research(self) -> bool:
        print_section_header("Phase 1 — Exam Research")
        agent = self._agent(ExamResearchAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            country=self.config.country,
            audience=self.config.audience,
            publishing_region=self.config.publishing_region or self.config.country,
        )
        self.state.research = result.json_output
        passed, reason = validate_opportunity(result.json_output)
        print_gate("ExamResearchAgent", "PASS" if passed else "FAIL", reason)
        if not passed:
            self.state.pipeline_status = "GATE_FAILED"
            self.state.gate_failed_at = "ExamResearchAgent"
            self._save_state()
            return False
        self.state.completed_agents.append("ExamResearchAgent")
        self._save_state()
        return True

    # ── Phase 2: Profitability ────────────────────────────────────────────────

    def run_profitability(self) -> bool:
        print_section_header("Phase 2 — Profitability Analysis")
        profit_rules = load_profitability_rules()
        rule_key = "india_pothi" if self.platform == "pothi" else "global_kdp"
        rule = profit_rules.get(rule_key, {})

        selling_price = rule.get(
            "default_selling_price",
            599 if self.platform == "pothi" else 24.99,
        )
        print_cost = estimate_print_cost(
            self.config.target_page_count, self.platform,
            self.config.interior, profit_rules,
        )

        agent = self._agent(ProfitabilityAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            country=self.config.country,
            platform=self.platform,
            estimated_page_count=self.config.target_page_count,
            trim_size=self._trim_size,
            interior=self.config.interior,
            target_selling_price=selling_price,
            research_report=self.state.research or {},
        )
        self.state.profitability = result.json_output
        passed, reason = validate_profitability(result.json_output)
        print_gate("ProfitabilityAgent", "PASS" if passed else "FAIL", reason)
        if not passed:
            self.state.pipeline_status = "GATE_FAILED"
            self.state.gate_failed_at = "ProfitabilityAgent"
            self._save_state()
            return False
        self.state.completed_agents.append("ProfitabilityAgent")
        self._save_state()
        return True

    # ── Phase 3: Content Research ─────────────────────────────────────────────

    def run_content_research(self) -> None:
        print_section_header("Phase 3 — Syllabus & Strategy")

        # Syllabus
        print_step("3a", "SyllabusAgent", "running")
        syllabus_agent = self._agent(SyllabusAgent)
        syl_result = syllabus_agent._safe_execute(
            exam_name=self.config.exam_name,
            research_report=self.state.research or {},
        )
        self.state.syllabus = syl_result.json_output
        print_step("   ", "SyllabusAgent", "pass")

        # Preparation Strategy
        print_step("3b", "PreparationStrategyAgent", "running")
        strat_agent = self._agent(PreparationStrategyAgent)
        strat_result = strat_agent._safe_execute(
            exam_name=self.config.exam_name,
            audience=self.config.audience,
            syllabus=self.state.syllabus or {},
        )
        self.state.preparation_strategy = strat_result.json_output
        print_step("   ", "PreparationStrategyAgent", "pass")

        self.state.completed_agents.extend(["SyllabusAgent", "PreparationStrategyAgent"])
        self._save_state()

    # ── Phase 4: System Design ────────────────────────────────────────────────

    def run_system_design(self) -> None:
        print_section_header("Phase 4 — Learning System Design")
        agent = self._agent(LearningSystemDesignAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            research_report=self.state.research or {},
            syllabus=self.state.syllabus or {},
            preparation_strategy=self.state.preparation_strategy or {},
            target_page_count=self.config.target_page_count,
        )
        self.state.learning_system_design = result.json_output
        self.state.completed_agents.append("LearningSystemDesignAgent")
        self._save_state()

    # ── Phase 5: Book Architecture ────────────────────────────────────────────

    def run_architecture(self, feedback: list[str] | None = None, iteration: int = 1) -> None:
        print_section_header(f"Phase 5 — Book Architecture (iter {iteration})")
        page_budget = self.config.target_page_count + 20
        agent = self._agent(BookArchitectAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            platform=self.platform,
            learning_system_design=self.state.learning_system_design or {},
            syllabus=self.state.syllabus or {},
            profitability_page_limit=page_budget,
            trim_size=self._trim_size,
            feedback=feedback,
            iteration=iteration,
        )
        self.state.book_blueprint = result.json_output
        if "BookArchitectAgent" not in self.state.completed_agents:
            self.state.completed_agents.append("BookArchitectAgent")
        self._save_state()

    # ── Phase 6: Section Writing ──────────────────────────────────────────────

    def run_section_writing(self, feedback: list[str] | None = None, iteration: int = 1) -> None:
        print_section_header(f"Phase 6 — Section Writing (iter {iteration})")
        agent = self._agent(SectionWriterAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            book_blueprint=self.state.book_blueprint or {},
            syllabus=self.state.syllabus or {},
            learning_system_design=self.state.learning_system_design or {},
            feedback=feedback,
            iteration=iteration,
        )
        self.state.section_files = result.json_output.get("section_files", [])
        if "SectionWriterAgent" not in self.state.completed_agents:
            self.state.completed_agents.append("SectionWriterAgent")
        self._save_state()

    # ── Phase 7: Assembly ─────────────────────────────────────────────────────

    def run_assembly(self, iteration: int = 1) -> None:
        print_section_header(f"Phase 7 — Manuscript Assembly (iter {iteration})")
        agent = self._agent(ManuscriptAssemblerAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            book_blueprint=self.state.book_blueprint or {},
            section_files=self.state.section_files,
            platform=self.platform,
            trim_size=self._trim_size,
            research_report=self.state.research or {},
            iteration=iteration,
        )
        # Store the manuscript text
        ms_path = self.out_dir / "08_full_manuscript.md"
        self.state.manuscript_path = str(ms_path)
        if "ManuscriptAssemblerAgent" not in self.state.completed_agents:
            self.state.completed_agents.append("ManuscriptAssemblerAgent")
        self._save_state()

    # ── Phase 8: Review Loop ──────────────────────────────────────────────────

    def run_review_loop(self) -> bool:
        """Execute the review-revise feedback loop. Return True if review passes."""
        max_iter = self.config.max_review_iterations
        review_agent = self._agent(ReviewAgent)
        arch_agent = self._agent(BookArchitectAgent)
        writer_agent = self._agent(SectionWriterAgent)
        assembler_agent = self._agent(ManuscriptAssemblerAgent)

        for iteration in range(1, max_iter + 1):
            self.state.current_iteration = iteration
            print_section_header(f"Phase 8 — Review (iteration {iteration}/{max_iter})")

            # Load manuscript
            manuscript = self._load_manuscript()

            result = review_agent._safe_execute(
                exam_name=self.config.exam_name,
                manuscript=manuscript,
                book_blueprint=self.state.book_blueprint or {},
                learning_system_design=self.state.learning_system_design or {},
                profitability_report=self.state.profitability or {},
                iteration=iteration,
            )
            self.state.review = result.json_output
            passed, reason = validate_review(result.json_output)
            print_gate("ReviewAgent", "PASS" if passed else "FAIL", reason)

            if passed:
                self.state.completed_agents.append(f"ReviewAgent_iter{iteration}")
                self._save_state()
                return True

            if iteration >= max_iter:
                console.print(
                    f"[bold red]Review failed after {max_iter} iterations. "
                    f"Marking as REJECTED_FOR_NOW.[/bold red]"
                )
                self.state.pipeline_status = "GATE_FAILED"
                self.state.gate_failed_at = "ReviewAgent"
                self._save_state()
                return False

            # Extract feedback and revise
            arch_feedback = result.json_output.get("feedback_for_book_architect", [])
            writer_feedback = result.json_output.get("feedback_for_section_writer", [])
            assembler_feedback = result.json_output.get("feedback_for_manuscript_assembler", [])

            console.print(f"[yellow]Review failed — revising (iteration {iteration})...[/yellow]")

            # Revise architecture if needed
            if arch_feedback:
                self.run_architecture(feedback=arch_feedback, iteration=iteration + 1)

            # Rewrite sections
            self.run_section_writing(feedback=writer_feedback, iteration=iteration + 1)

            # Reassemble
            self.run_assembly(iteration=iteration + 1)

        return False

    # ── Phase 9: Compliance ───────────────────────────────────────────────────

    def run_compliance(self) -> bool:
        print_section_header("Phase 9 — Compliance Check")
        manuscript = self._load_manuscript()
        agent = self._agent(ComplianceAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            manuscript=manuscript,
            platform=self.platform,
            cover_brief=self.state.cover_brief,
            listing_metadata=self.state.listing,
        )
        self.state.compliance = result.json_output
        passed, reason = validate_compliance(result.json_output)
        print_gate("ComplianceAgent", "PASS" if passed else "FAIL", reason)
        if not passed:
            self.state.pipeline_status = "GATE_FAILED"
            self.state.gate_failed_at = "ComplianceAgent"
            self._save_state()
            return False
        self.state.completed_agents.append("ComplianceAgent")
        self._save_state()
        return True

    # ── Phase 10: Publishing Assets ───────────────────────────────────────────

    def run_publishing_assets(self) -> None:
        print_section_header("Phase 10 — Publishing Assets")
        blueprint = self.state.book_blueprint or {}
        book_title = blueprint.get("book_title", self.config.exam_name + " Workbook")
        book_subtitle = blueprint.get("book_subtitle", "Preparation Tracker & Planner")
        page_count = blueprint.get("total_planned_pages", self.config.target_page_count)
        manuscript = self._load_manuscript()

        # Cover brief
        print_step("10a", "CoverBriefAgent", "running")
        cover_agent = self._agent(CoverBriefAgent)
        cover_result = cover_agent._safe_execute(
            exam_name=self.config.exam_name,
            book_title=book_title,
            book_subtitle=book_subtitle,
            platform=self.platform,
            page_count=page_count,
            trim_size=self._trim_size,
            interior=self.config.interior,
            research_report=self.state.research or {},
        )
        self.state.cover_brief = cover_result.json_output
        print_step("   ", "CoverBriefAgent", "pass")

        # Listing
        print_step("10b", "ListingAgent", "running")
        listing_agent = self._agent(ListingAgent)
        listing_result = listing_agent._safe_execute(
            exam_name=self.config.exam_name,
            book_title=book_title,
            book_subtitle=book_subtitle,
            platform=self.platform,
            target_audience=self.config.audience,
            manuscript=manuscript,
            research_report=self.state.research or {},
        )
        self.state.listing = listing_result.json_output
        print_step("   ", "ListingAgent", "pass")

        self.state.completed_agents.extend(["CoverBriefAgent", "ListingAgent"])
        self._save_state()

    # ── Phase 11: Final Approval ──────────────────────────────────────────────

    def run_final_approval(self) -> None:
        print_section_header("Phase 11 — Final Approval")
        agent = self._agent(FinalApprovalAgent)
        result = agent._safe_execute(
            exam_name=self.config.exam_name,
            research_report=self.state.research or {},
            profitability_report=self.state.profitability or {},
            review_report=self.state.review or {},
            compliance_report=self.state.compliance or {},
            listing_assets=self.state.listing or {},
            cover_brief=self.state.cover_brief or {},
            iteration_count=self.state.current_iteration,
        )
        self.state.final_approval = result.json_output
        self.state.completed_agents.append("FinalApprovalAgent")
        self.state.pipeline_status = "COMPLETE"
        self._save_state()

        status = result.json_output.get("final_status", "UNKNOWN")
        if status == "READY_FOR_HUMAN_REVIEW":
            console.print(f"\n[bold green]✓ READY FOR HUMAN REVIEW[/bold green]")
        elif status == "NEEDS_REVISION":
            console.print(f"\n[bold yellow]⚠ NEEDS REVISION[/bold yellow]")
        else:
            console.print(f"\n[bold red]✗ REJECTED FOR NOW[/bold red]")

    # ── Phase 12: Generate Output Files ──────────────────────────────────────

    def run_output_generation(self) -> None:
        """Generate DOCX and (if possible) PDF from the manuscript."""
        print_section_header("Phase 12 — Output File Generation")
        manuscript = self._load_manuscript()
        blueprint = self.state.book_blueprint or {}
        book_title = blueprint.get("book_title", self.config.exam_name)
        book_subtitle = blueprint.get("book_subtitle", "")

        # DOCX
        try:
            from .generators.docx_generator import markdown_to_docx
            docx_path = str(self.out_dir / "08_full_manuscript.docx")
            markdown_to_docx(
                manuscript, docx_path,
                trim_size=self._trim_size, title=book_title,
            )
            console.print(f"[green]✓ DOCX:[/green] {docx_path}")
        except Exception as e:
            console.print(f"[yellow]⚠ DOCX generation failed:[/yellow] {e}")

        # PDF
        try:
            from .generators.pdf_generator import generate_pdf
            pdf_path = str(self.out_dir / "08_full_manuscript.pdf")
            generate_pdf(
                manuscript, pdf_path,
                book_title=book_title,
                book_subtitle=book_subtitle,
                exam_name=self.config.exam_name,
                trim_size=self._trim_size,
                interior=self.config.interior,
            )
            console.print(f"[green]✓ PDF:[/green] {pdf_path}")
        except Exception as e:
            console.print(f"[yellow]⚠ PDF generation failed:[/yellow] {e}")

        # Cover spec
        try:
            from .generators.cover_spec_generator import generate_cover_spec
            page_count = blueprint.get("total_planned_pages", self.config.target_page_count)
            spec_result = generate_cover_spec(
                book_title=book_title,
                book_subtitle=book_subtitle,
                exam_name=self.config.exam_name,
                platform=self.platform,
                page_count=page_count,
                trim_size=self._trim_size,
                year=current_year(),
                output_dir=str(self.out_dir),
            )
            save_json(spec_result["spec"], self.out_dir / "cover_spec.json")
            save_markdown(spec_result["markdown"], self.out_dir / "cover_spec.md")
            console.print(f"[green]✓ Cover spec generated[/green]")
        except Exception as e:
            console.print(f"[yellow]⚠ Cover spec failed:[/yellow] {e}")

    # ── Full Pipeline Run ─────────────────────────────────────────────────────

    def run(self) -> PipelineState:
        """Execute the complete pipeline and return final state."""
        print_banner(
            f"Scholvera Publishing Factory\n"
            f"Exam: {self.config.exam_name} | Platform: {self.platform}"
        )
        console.print(f"Output directory: [dim]{self.out_dir}[/dim]\n")

        try:
            # Gate 1: Research
            if not self.run_research():
                return self._fail_state("Opportunity score too low")

            # Gate 2: Profitability
            if not self.run_profitability():
                return self._fail_state("Profitability gate failed")

            # Content research (no gate)
            self.run_content_research()
            self.run_system_design()

            # Initial architecture + writing + assembly
            self.run_architecture(iteration=1)
            self.run_section_writing(iteration=1)
            self.run_assembly(iteration=1)

            # Gate 3: Review loop
            if not self.run_review_loop():
                return self._fail_state("Review gate failed after max iterations")

            # Gate 4: Compliance
            if not self.run_compliance():
                return self._fail_state("Compliance gate failed")

            # Publishing assets (no gate)
            self.run_publishing_assets()

            # Final approval
            self.run_final_approval()

            # Generate files
            self.run_output_generation()

            self._print_summary()

        except KeyboardInterrupt:
            console.print("\n[bold red]Pipeline interrupted by user.[/bold red]")
            self.state.pipeline_status = "ERROR"
        except Exception as e:
            console.print(f"\n[bold red]Pipeline error:[/bold red] {e}")
            console.print(traceback.format_exc())
            self.state.pipeline_status = "ERROR"

        self._save_state()
        return self.state

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _load_manuscript(self) -> str:
        if self.state.manuscript_path and Path(self.state.manuscript_path).exists():
            return Path(self.state.manuscript_path).read_text(encoding="utf-8")
        # Fallback: search for it
        ms_path = self.out_dir / "08_full_manuscript.md"
        if ms_path.exists():
            return ms_path.read_text(encoding="utf-8")
        return "[Manuscript not yet generated]"

    def _fail_state(self, reason: str) -> PipelineState:
        console.print(f"\n[bold red]Pipeline stopped: {reason}[/bold red]")
        self.state.pipeline_status = "GATE_FAILED"
        self._save_state()
        return self.state

    def _save_state(self) -> None:
        state_data = {
            "exam_slug": self.state.exam_slug,
            "exam_name": self.config.exam_name,
            "platform": self.platform,
            "pipeline_status": self.state.pipeline_status,
            "gate_failed_at": self.state.gate_failed_at,
            "completed_agents": self.state.completed_agents,
            "failed_agents": self.state.failed_agents,
            "current_iteration": self.state.current_iteration,
            "output_dir": str(self.out_dir),
        }
        save_json(state_data, self.out_dir / "pipeline_state.json")

    def _print_summary(self) -> None:
        console.print()
        console.rule("[bold]Pipeline Complete[/bold]")
        console.print(f"  Exam:      {self.config.exam_name}")
        console.print(f"  Platform:  {self.platform}")
        console.print(f"  Output:    {self.out_dir}")
        approval = self.state.final_approval or {}
        console.print(f"  Status:    [bold]{approval.get('final_status', 'UNKNOWN')}[/bold]")
        console.print(f"  Agents completed: {len(self.state.completed_agents)}")
        console.print()


def run_portfolio(base_output_dir: str = "outputs") -> None:
    """Standalone portfolio analysis run."""
    settings = load_settings()
    llm = LLMClient(settings)
    agent = PortfolioManagerAgent(llm, "portfolio", base_output_dir)
    result = agent._safe_execute(base_output_dir=base_output_dir)
    console.print(f"[green]Portfolio report generated:[/green]")
    for f in result.output_files:
        console.print(f"  {f}")
