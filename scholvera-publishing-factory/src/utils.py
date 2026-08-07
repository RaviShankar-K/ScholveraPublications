"""Utility functions for the Scholvera Publishing Factory."""

from __future__ import annotations
import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()


# ── Slug & Path Helpers ────────────────────────────────────────────────────────

def slugify(text: str) -> str:
    """Convert exam name to filesystem-safe slug: 'GATE EE 2027' → 'gate_ee_2027'."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[\s-]+", "_", text)


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def output_path(exam_slug: str, base_dir: str = "outputs") -> Path:
    return ensure_dir(Path(base_dir) / exam_slug)


# ── File I/O ───────────────────────────────────────────────────────────────────

def save_markdown(content: str, path: str | Path) -> None:
    Path(path).write_text(content, encoding="utf-8")


def save_json(data: dict[str, Any], path: str | Path) -> None:
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_markdown(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path) as f:
        return yaml.safe_load(f)


def load_prompt(prompt_file: str) -> str:
    """Load a prompt file from the prompts/ directory."""
    prompt_path = Path("prompts") / prompt_file
    if not prompt_path.exists():
        # Try relative to project root
        prompt_path = Path(__file__).parent.parent / "prompts" / prompt_file
    return prompt_path.read_text(encoding="utf-8")


# ── Console Output ─────────────────────────────────────────────────────────────

def print_banner(text: str, style: str = "bold blue") -> None:
    console.print(Panel(Text(text, style=style), expand=False))


def print_step(step: str, agent: str, status: str = "running") -> None:
    icons = {"running": "⟳", "pass": "✓", "fail": "✗", "skip": "→", "warn": "⚠"}
    icon = icons.get(status, "•")
    colors = {"running": "yellow", "pass": "green", "fail": "red", "skip": "dim", "warn": "orange1"}
    color = colors.get(status, "white")
    console.print(f"[{color}]{icon}[/{color}]  [{color}]{step:3s}[/{color}]  {agent}")


def print_gate(agent: str, decision: str, reason: str = "") -> None:
    if decision == "PASS":
        console.print(f"  [bold green]GATE PASS[/bold green] — {agent}" + (f": {reason}" if reason else ""))
    else:
        console.print(f"  [bold red]GATE FAIL[/bold red] — {agent}" + (f": {reason}" if reason else ""))


def print_section_header(title: str) -> None:
    console.rule(f"[bold]{title}[/bold]")


# ── Config Loaders ─────────────────────────────────────────────────────────────

def load_settings() -> dict[str, Any]:
    return load_yaml("config/settings.yaml")


def load_platform_rules() -> dict[str, Any]:
    return load_yaml("config/platform_rules.yaml")


def load_profitability_rules() -> dict[str, Any]:
    return load_yaml("config/profitability_rules.yaml")


def load_known_exams() -> dict[str, Any]:
    data = load_yaml("config/exams.yaml")
    return data.get("known_exams", {})


# ── Timestamp ─────────────────────────────────────────────────────────────────

def now_str() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def current_year() -> int:
    return datetime.now().year


# ── Misc ──────────────────────────────────────────────────────────────────────

def truncate(text: str, max_chars: int = 2000) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n[... truncated to {max_chars} chars ...]"


def word_count(text: str) -> int:
    return len(text.split())


def char_count(text: str) -> int:
    return len(text)


def detect_platform(exam_name: str, country: str) -> str:
    """Determine platform from exam name and country."""
    india_signals = ["india", "indian", "gate", "upsc", "jee", "neet",
                     "cat ", "iit", "iim", "cse", "ies", "ese", "bsnl",
                     "ssc", "rrb", "nabard", "sebi", "rbi"]
    combined = (exam_name + " " + country).lower()
    if any(s in combined for s in india_signals):
        return "pothi"
    return "amazon_kdp"


def compute_spine_width(page_count: int, platform: str) -> float:
    """Compute spine width in inches."""
    if platform == "pothi":
        return round(page_count * 0.002252, 4)
    # amazon_kdp white 60# paper
    return round(page_count / 444, 4)


def estimate_print_cost(
    page_count: int, platform: str, interior: str, rules: dict[str, Any]
) -> float:
    """Estimate print cost from profitability rules."""
    if platform == "pothi":
        r = rules.get("india_pothi", {})
        if interior == "color":
            base = r.get("print_cost_estimate", {}).get("color_base_cost", 100)
            per_page = r.get("print_cost_estimate", {}).get("color_per_page_rate", 3.50)
        else:
            base = r.get("print_cost_estimate", {}).get("bw_base_cost", 60)
            per_page = r.get("print_cost_estimate", {}).get("bw_per_page_rate", 0.85)
        return round(base + page_count * per_page, 2)
    else:
        r = rules.get("global_kdp", {})
        if interior == "color":
            base = r.get("print_cost_estimate", {}).get("us_color_fixed", 0.85)
            per_page = r.get("print_cost_estimate", {}).get("us_color_per_page", 0.07)
        else:
            base = r.get("print_cost_estimate", {}).get("us_bw_fixed", 0.85)
            per_page = r.get("print_cost_estimate", {}).get("us_bw_per_page", 0.012)
        return round(base + page_count * per_page, 2)
