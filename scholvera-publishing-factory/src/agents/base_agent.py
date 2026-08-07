"""Base agent class for all Scholvera Publishing Factory agents."""

from __future__ import annotations
import json
import traceback
from pathlib import Path
from typing import Any

from ..llm_client import LLMClient
from ..models import AgentResult
from ..utils import (
    console, save_markdown, save_json, load_prompt,
    output_path, print_step, ensure_dir
)


class BaseAgent:
    """Base class providing LLM access, prompt loading, and output saving."""

    name: str = "BaseAgent"
    prompt_file: str = ""

    def __init__(self, llm: LLMClient, exam_slug: str, base_output_dir: str = "outputs"):
        self.llm = llm
        self.exam_slug = exam_slug
        self.output_dir = output_path(exam_slug, base_output_dir)

    @property
    def system_prompt(self) -> str:
        if self.prompt_file:
            return load_prompt(self.prompt_file)
        return f"You are {self.name}, an AI agent for Scholvera Publications."

    def _save(self, md_content: str, json_data: dict[str, Any],
              md_filename: str, json_filename: str) -> list[str]:
        """Save markdown and JSON outputs; return list of saved paths."""
        files = []
        if md_content:
            md_path = self.output_dir / md_filename
            save_markdown(md_content, md_path)
            files.append(str(md_path))
        if json_data:
            json_path = self.output_dir / json_filename
            save_json(json_data, json_path)
            files.append(str(json_path))
        return files

    def _result(
        self,
        status: str,
        gate_decision: str | None,
        md: str,
        data: dict[str, Any],
        files: list[str],
        error: str | None = None,
        iteration: int = 1,
    ) -> AgentResult:
        return AgentResult(
            agent_name=self.name,
            exam_slug=self.exam_slug,
            status=status,
            gate_decision=gate_decision,
            markdown_output=md,
            json_output=data,
            output_files=files,
            error=error,
            iteration=iteration,
        )

    def _call_llm(self, user_prompt: str) -> tuple[str, dict[str, Any]]:
        """Call LLM with system prompt and user prompt; return (markdown, json)."""
        return self.llm.complete_with_parse(self.system_prompt, user_prompt)

    def execute(self, **kwargs) -> AgentResult:
        raise NotImplementedError("Subclasses must implement execute()")

    def _safe_execute(self, **kwargs) -> AgentResult:
        """Wrap execute with error handling."""
        try:
            print_step("RUN", self.name, "running")
            result = self.execute(**kwargs)
            status_icon = "pass" if result.gate_decision in (None, "PASS") else "fail"
            print_step("   ", self.name, status_icon)
            return result
        except Exception as e:
            err = traceback.format_exc()
            console.print(f"[red]ERROR in {self.name}:[/red] {e}")
            return self._result("ERROR", None, "", {}, [], error=str(e))
