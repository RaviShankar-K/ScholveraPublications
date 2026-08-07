# Scholvera Publishing Factory v2.0

AI-powered multi-agent publishing pipeline for Scholvera Publications.

Researches profitable exams, designs exam-specific workbooks, generates manuscripts, reviews quality, checks profitability, verifies platform compliance, and produces all publishing assets — automatically.

---

## What It Does

Given an exam name, country, and audience, the pipeline:

1. **Researches** the exam market and scores opportunity (0–100)
2. **Calculates** profitability for Pothi (India) or Amazon KDP (international)
3. **Studies** the syllabus and how successful candidates prepare
4. **Designs** the optimal workbook system — not a generic template, but purpose-built for each exam
5. **Writes** complete, publication-ready workbook sections
6. **Assembles** the full manuscript with front matter, copyright, TOC, and all sections
7. **Reviews** quality across 8 dimensions and revises up to 5 times
8. **Checks compliance** against platform rules and legal requirements
9. **Generates** cover brief, listing copy, and all publishing assets
10. **Produces** a DOCX + PDF of the complete manuscript

**Important:** The pipeline never auto-publishes. Every book requires human review and approval before submission to any platform.

---

## Quick Start

### 1. Clone and set up

```bash
cd scholvera-publishing-factory
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 2. Verify your environment

```bash
python main.py check-env
```

### 3. Run the pipeline

```bash
# GATE Electrical Engineering (India → Pothi)
python main.py run \
  --exam "GATE Electrical Engineering" \
  --country "India" \
  --audience "engineering students preparing for GATE EE"

# CFA Level I (US → Amazon KDP)
python main.py run \
  --exam "CFA Level I" \
  --country "US" \
  --audience "working professionals and finance students"

# USMLE Step 1 (US → Amazon KDP)
python main.py run \
  --exam "USMLE Step 1" \
  --country "US" \
  --audience "medical students in pre-clinical years"

# PMP Certification
python main.py run \
  --exam "PMP Certification" \
  --country "US" \
  --audience "project managers seeking PMI certification"
```

### 4. Check portfolio recommendations

```bash
python main.py portfolio
```

---

## CLI Reference

### `run` command

```
python main.py run [OPTIONS]

Required:
  --exam / -e              Exam name (e.g., "GATE EE", "CFA Level I")
  --country / -c           Target country (e.g., "India", "US")
  --audience / -a          Target audience description

Optional:
  --platform / -p          Platform: auto | pothi | amazon_kdp  [default: auto]
  --trim-size              Trim size: auto | 8x11 | 8.5x11 | 6x9  [default: auto]
  --interior               Interior: black-white | color  [default: black-white]
  --target-page-count      Target page count  [default: 200]
  --max-review-iterations  Max review-revise cycles (1-5)  [default: 3]
  --publishing-region      Publishing region  [default: same as country]
```

### Platform Auto-Detection

If `--platform auto` (default):
- Indian exam or Indian country → **Pothi.com**
- International exam → **Amazon KDP**

Detection looks at exam name and country. Override with `--platform pothi` or `--platform amazon_kdp`.

---

## Output Structure

Each run creates `outputs/{exam_slug}/`:

```
outputs/gate_electrical_engineering/
  01_research_report.md        # Market research
  01_research.json
  02_profitability_report.md   # Profitability analysis
  02_profitability.json
  03_syllabus.md               # Structured syllabus
  03_syllabus.json
  04_preparation_strategy.md   # How top scorers prepare
  04_preparation_strategy.json
  05_learning_system_design.md # Which workbook sections are needed and why
  05_learning_system_design.json
  06_book_blueprint.md         # Complete blueprint: every section, worksheet, table
  06_book_blueprint.json
  sections/                    # Individual section markdown files
    01_master_syllabus_dashboard.md
    02_formula_mastery_log.md
    ...
  08_full_manuscript.md        # Complete assembled manuscript
  08_full_manuscript.docx      # Word document
  08_full_manuscript.pdf       # Print-ready PDF
  08_assembly_status.json
  09_review_report.md          # Quality review
  09_review.json
  10_compliance_report.md      # Platform compliance check
  10_compliance.json
  11_cover_brief.md            # Designer-ready cover brief
  11_cover_specs.json
  12_listing.md                # Listing copy (description, keywords, categories)
  12_listing.json
  13_final_approval.md         # Go/no-go recommendation
  13_final_approval.json
  cover_spec.md                # Print-ready cover dimensions
  cover_spec.json
  pipeline_state.json          # Pipeline run state
```

---

## Quality Gates

The pipeline has 4 gates. If any gate fails, the pipeline stops.

| Gate | Agent | Threshold | Action if Fail |
|---|---|---|---|
| Opportunity | ExamResearchAgent | Score ≥ 75/100 | STOP — market not strong enough |
| Profitability | ProfitabilityAgent | Margin ≥ 30% AND realistic price | STOP — not profitable |
| Review | ReviewAgent | Utility ≥ 85, Publishability ≥ 90, Commercial ≥ 80 | REVISE (up to 5 iterations) |
| Compliance | ComplianceAgent | Zero critical failures | STOP — fix compliance issues |

### Review Feedback Loop

If review fails:
1. Review Agent generates structured feedback for each agent
2. Book Architect revises the blueprint
3. Section Writer rewrites affected sections
4. Manuscript Assembler reassembles
5. Review Agent scores again

Maximum 5 iterations. After 5 failures: `REJECTED_FOR_NOW` status.

---

## How Each Exam Gets Its Own Workbook Design

**Critical rule:** The pipeline does NOT apply the GATE EE workbook structure to every exam.

The **Learning System Design Agent** (Step 5) decides from scratch what sections each exam needs.

Examples of how different exams get different designs:

| Exam | Key Sections |
|---|---|
| GATE EE | Syllabus tracker, Formula log, PYQ tracker, Error logbook, Mock analytics, Revision cycles, Sprint planner |
| CFA Level I | Reading tracker (all 57 readings), QBank analytics, Formula vault (ethics-specific), Mock analytics, Readiness dashboard |
| USMLE Step 1 | System-wise tracker, QBank tracker, Anki review log, NBME analytics, Weak concept log, Pathology/Pharma focus |
| PMP | Domain tracker (People/Process/Business), Scenario question log, Process group planner, Readiness dashboard |
| UPSC CSE | Subject tracker, Answer writing log, Current affairs tracker, Mock analytics, Essay practice log |

The agent decides which components to include or exclude based on documented candidate pain points.

---

## Adding a New Exam

1. **Run the pipeline** — it handles unknown exams by researching from scratch
2. **Optionally add to `config/exams.yaml`** for faster initialization with known defaults
3. **Optionally add a reference book** to `reference_books/{exam_slug}/` — the pipeline can learn design patterns from it

---

## Adding a Reference Book

Reference books help the pipeline understand design patterns, quality standards, and section structures that work.

To add a reference:
1. Copy the book's build script (Python) to `reference_books/{exam_slug}/`
2. The GATE EE reference is already at `reference_books/gate_ee/GATE_EE_2027_Build_Script.py`
3. The Learning System Design Agent reads reference patterns but does not copy them blindly

The reference script is used for:
- ReportLab/PDF generation patterns (font embedding, section markers, print-friendly layouts)
- Section structure inspiration (what worked for a similar exam)
- Typography and layout conventions

---

## Profitability Estimates

**Important:** All profitability numbers are ESTIMATES. Platform pricing changes without notice.

| Platform | Estimate Basis | Where to Verify |
|---|---|---|
| Pothi.com | `config/profitability_rules.yaml` | pothi.com → Pricing Calculator |
| Amazon KDP | `config/profitability_rules.yaml` | kdp.amazon.com → Pricing |

Before publishing any book:
- Run the actual platform calculator with your final page count and selling price
- The pipeline estimates are for GO/NO-GO decisions only, not final royalty projections

---

## Platform Rules

Platform specs are in `config/platform_rules.yaml`. Key specs:

### Pothi.com (India)
- Preferred trim: 8 × 11 inches
- Interior: Black & White
- All fonts must be embedded (Liberation Sans, not unembedded Helvetica)
- PDF post-processing strips ghost Helvetica/Symbol font declarations (same as GATE EE reference script)

### Amazon KDP (International)
- Preferred trim: 8.5 × 11 inches
- Interior: Black & White
- All fonts embedded; PDF/X-1a:2001 preferred

Both platforms are configured in `platform_rules.yaml` — update as platform specs change.

---

## API Key Setup

The pipeline supports two LLM providers. Configure in `config/settings.yaml`:

```yaml
llm:
  provider: anthropic          # anthropic | openai
  model: claude-opus-4-8       # or gpt-4o
```

Environment variables (in `.env`):
```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
```

Default: Anthropic Claude (`claude-opus-4-8`). For cost-sensitive runs, change to `claude-sonnet-4-6`.

---

## Human Approval Process

The pipeline ends with `FinalApprovalAgent` which issues one of:

| Status | Meaning | Next Action |
|---|---|---|
| `READY_FOR_HUMAN_REVIEW` | All gates passed | Publisher reviews manuscript, verifies platform specs, uploads |
| `NEEDS_REVISION` | Fixable issues remain | Address feedback, re-run affected stages |
| `REJECTED_FOR_NOW` | Fundamental issues | Review research/profitability; re-run when conditions change |

**The pipeline never submits to any platform.** Always requires human approval.

The `13_final_approval.md` file contains a specific checklist for the human publisher including:
- Verify print cost on live platform calculator
- Upload manuscript PDF and check interior preview
- Upload cover PDF and verify spine alignment
- Check listing description character count
- Confirm ISBN assignment

---

## Running Tests

```bash
# All tests
pytest tests/

# Specific test file
pytest tests/test_compliance.py -v

# With coverage
pytest tests/ --cov=src --cov-report=term-missing
```

Tests cover:
- Platform auto-detection logic
- Profitability calculations
- Gate thresholds
- Manuscript content checks
- Copyright completeness checks

---

## Configuration Reference

### `config/settings.yaml`
- LLM provider, model, tokens, temperature
- Pipeline defaults (output dir, max iterations)
- Quality gate thresholds

### `config/platform_rules.yaml`
- Pothi and KDP trim sizes, margins, bleed, cover specs
- **Update when platforms change their specs**

### `config/profitability_rules.yaml`
- Print cost formulas, royalty rates, minimum thresholds
- **Update when platform pricing changes**

### `config/exams.yaml`
- Known exams with pre-configured platform, audience, and workbook type
- Add new exams here for faster pipeline initialization

---

## PDF Generation

The PDF generator (`src/generators/pdf_generator.py`) is modeled on the GATE EE 2027 reference script (`reference_books/gate_ee/GATE_EE_2027_Build_Script.py`).

Key implementation details (same as reference):
- **Liberation Sans** (embedded TTF) instead of unembedded Helvetica — required for Pothi
- **DejaVu Sans** for checkbox glyph (U+2610)
- **`_SectionMarker` flowable** records section names per page for accurate running headers
- **Auto row heights** (`rowHeights=None`) to prevent text overflow in tables
- **Post-processing** strips ghost Helvetica/Symbol declarations via pypdf
- **`pdffonts` verification** confirms all fonts are embedded after build

Requires: `reportlab`, `pypdf`, Liberation Sans fonts, DejaVu Sans fonts.

Run `python main.py check-env` to verify fonts are available.

---

## Architecture Overview

```
main.py                          CLI entry point (typer)
├── src/pipeline.py              Main orchestrator
│   ├── src/models.py            Pydantic data models
│   ├── src/llm_client.py        LLM abstraction (Claude / OpenAI)
│   ├── src/validators.py        Gate validators
│   ├── src/utils.py             Utilities, config loaders, helpers
│   ├── src/agents/
│   │   ├── base_agent.py        Base class for all agents
│   │   ├── exam_research_agent.py
│   │   ├── profitability_agent.py
│   │   ├── syllabus_agent.py
│   │   ├── preparation_strategy_agent.py
│   │   ├── learning_system_design_agent.py
│   │   ├── book_architect_agent.py
│   │   ├── section_writer_agent.py
│   │   ├── manuscript_assembler_agent.py
│   │   ├── review_agent.py
│   │   ├── compliance_agent.py
│   │   ├── cover_brief_agent.py
│   │   ├── listing_agent.py
│   │   ├── final_approval_agent.py
│   │   └── portfolio_manager_agent.py
│   └── src/generators/
│       ├── markdown_generator.py
│       ├── docx_generator.py    (python-docx)
│       ├── pdf_generator.py     (reportlab + pypdf)
│       └── cover_spec_generator.py
├── config/                      YAML configuration
├── prompts/                     14 agent system prompts
├── reference_books/             Reference build scripts
└── outputs/                     All generated files
```

---

## Brand

**Scholvera Publications**
Contact: scholvera.books@gmail.com
