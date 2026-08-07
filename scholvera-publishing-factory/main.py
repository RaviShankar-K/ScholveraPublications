#!/usr/bin/env python3
"""
Scholvera Publishing Factory — CLI Entry Point

Usage:
  python main.py --exam "CFA Level I" --country "US" --audience "finance students"
  python main.py --exam "GATE EE" --country "India" --audience "engineering students"
  python main.py --exam "USMLE Step 1" --country "US" --audience "medical students"
  python main.py portfolio
"""

from __future__ import annotations
import os
import sys
from pathlib import Path

# Load .env before anything else
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import typer
from rich.console import Console

# Ensure project root is on path when run from any directory
sys.path.insert(0, str(Path(__file__).parent))

from src.models import ExamConfig
from src.pipeline import Pipeline, run_portfolio
from src.utils import detect_platform, print_banner, load_settings

app = typer.Typer(
    name="scholvera",
    help="Scholvera Publishing Factory — AI-powered exam workbook production pipeline.",
    add_completion=False,
)
console = Console()


@app.command()
def run(
    exam: str = typer.Option(..., "--exam", "-e", help="Exam name (e.g., 'GATE EE', 'CFA Level I')"),
    country: str = typer.Option(..., "--country", "-c", help="Target country (e.g., 'India', 'US')"),
    audience: str = typer.Option(..., "--audience", "-a", help="Target audience description"),
    platform: str = typer.Option("auto", "--platform", "-p", help="Platform: auto | pothi | amazon_kdp"),
    trim_size: str = typer.Option("auto", "--trim-size", help="Trim size: auto | 8x11 | 8.5x11 | 6x9"),
    interior: str = typer.Option("black-white", "--interior", help="Interior: black-white | color"),
    target_page_count: int = typer.Option(200, "--target-page-count", help="Target page count"),
    max_review_iterations: int = typer.Option(3, "--max-review-iterations", help="Max review-revise cycles (1-5)"),
    publishing_region: str = typer.Option("", "--publishing-region", help="Publishing region (defaults to country)"),
):
    """Run the full book production pipeline for a specific exam."""
    _check_api_keys()

    config = ExamConfig(
        exam_name=exam,
        country=country,
        audience=audience,
        platform=platform,
        trim_size=trim_size,
        interior=interior,
        target_page_count=max(50, min(target_page_count, 400)),
        max_review_iterations=max(1, min(max_review_iterations, 5)),
        publishing_region=publishing_region or country,
    )

    console.print(f"\n[bold]Exam:[/bold]          {exam}")
    console.print(f"[bold]Country:[/bold]       {country}")
    console.print(f"[bold]Audience:[/bold]      {audience}")
    console.print(f"[bold]Platform:[/bold]      {config.resolved_platform}")
    console.print(f"[bold]Trim Size:[/bold]     {trim_size}")
    console.print(f"[bold]Page Target:[/bold]   {target_page_count}")
    console.print(f"[bold]Max Iterations:[/bold] {max_review_iterations}\n")

    pipeline = Pipeline(config)
    state = pipeline.run()

    if state.pipeline_status == "COMPLETE":
        typer.echo(f"\nOutput: {state.output_dir}")
        raise typer.Exit(0)
    elif state.pipeline_status == "GATE_FAILED":
        console.print(f"\n[bold red]Pipeline stopped at gate: {state.gate_failed_at}[/bold red]")
        console.print(f"Check outputs/{state.exam_slug}/ for details.")
        raise typer.Exit(1)
    else:
        raise typer.Exit(2)


@app.command()
def portfolio(
    output_dir: str = typer.Option("outputs", "--output-dir", help="Base output directory"),
):
    """Run the Portfolio Manager to recommend next books to publish."""
    _check_api_keys()
    console.print("[bold]Running Portfolio Manager...[/bold]\n")
    run_portfolio(output_dir)


@app.command()
def check_env():
    """Verify environment setup — API keys, fonts, dependencies."""
    console.print("\n[bold]Scholvera Publishing Factory — Environment Check[/bold]\n")

    # API Keys
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")
    openai_key = os.environ.get("OPENAI_API_KEY", "")
    console.print(f"{'✓' if anthropic_key else '✗'} ANTHROPIC_API_KEY: {'set' if anthropic_key else 'NOT SET'}")
    console.print(f"{'✓' if openai_key else '○'} OPENAI_API_KEY: {'set' if openai_key else 'not set (optional)'}")

    # Settings
    try:
        settings = load_settings()
        provider = settings.get("llm", {}).get("provider", "unknown")
        model = settings.get("llm", {}).get("model", "unknown")
        console.print(f"✓ config/settings.yaml — provider={provider}, model={model}")
    except Exception as e:
        console.print(f"✗ config/settings.yaml: {e}")

    # Dependencies
    _check_dep("anthropic")
    _check_dep("openai")
    _check_dep("reportlab")
    _check_dep("pypdf")
    _check_dep("docx", import_name="docx")
    _check_dep("pydantic")
    _check_dep("yaml", import_name="yaml")
    _check_dep("tenacity")
    _check_dep("rich")

    # Fonts
    home = Path.home()
    font_paths = [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/Library/Fonts/LiberationSans-Regular.ttf",
        str(home / "Library/Fonts/LiberationSans-Regular.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/DejaVuSans.ttf",
        str(home / "Library/Fonts/DejaVuSans.ttf"),
    ]
    any_ls = any("Liberation" in p and Path(p).exists() for p in font_paths)
    any_dv = any("DejaVu" in p and Path(p).exists() for p in font_paths)
    console.print(f"{'✓' if any_ls else '⚠'} Liberation Sans fonts: {'found' if any_ls else 'NOT FOUND — PDF will use fallback font'}")
    console.print(f"{'✓' if any_dv else '⚠'} DejaVu fonts: {'found' if any_dv else 'NOT FOUND — checkboxes may not render'}")

    # Prompt files
    prompts_dir = Path("prompts")
    if prompts_dir.exists():
        prompt_count = len(list(prompts_dir.glob("*.md")))
        console.print(f"✓ prompts/ directory — {prompt_count} prompt files found")
    else:
        console.print("✗ prompts/ directory not found — run from project root")

    console.print()


def _check_dep(name: str, import_name: str | None = None) -> None:
    try:
        __import__(import_name or name)
        console.print(f"✓ {name}")
    except ImportError:
        console.print(f"✗ {name} — install with: pip install {name}")


def _check_api_keys() -> None:
    try:
        settings = load_settings()
        provider = settings.get("llm", {}).get("provider", "anthropic")
    except Exception:
        provider = "anthropic"

    if provider == "anthropic" and not os.environ.get("ANTHROPIC_API_KEY"):
        console.print("[bold red]Error:[/bold red] ANTHROPIC_API_KEY not set.")
        console.print("Copy .env.example to .env and add your API key.")
        raise typer.Exit(1)
    if provider == "openai" and not os.environ.get("OPENAI_API_KEY"):
        console.print("[bold red]Error:[/bold red] OPENAI_API_KEY not set.")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
