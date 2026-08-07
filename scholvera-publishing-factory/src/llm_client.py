"""LLM client abstraction supporting Anthropic Claude and OpenAI."""

from __future__ import annotations
import json
import re
import time
from typing import Any

import yaml
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


def _load_settings() -> dict[str, Any]:
    try:
        with open("config/settings.yaml") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {"llm": {"provider": "anthropic", "model": "claude-opus-4-8",
                        "max_tokens": 8192, "temperature": 0.7, "timeout": 120,
                        "batch_poll_interval": 15, "batch_max_wait": 3600}}


class LLMClient:
    """Unified LLM client supporting Claude and OpenAI with automatic retry.

    For Anthropic, multiple independent requests can be submitted as a single
    Batch API call via complete_batch() — 50 % cheaper and avoids per-minute
    rate-limit exhaustion that sequential calls hit on large section counts.
    """

    # Models that do not accept a temperature parameter
    _NO_TEMPERATURE_MODELS = {"claude-opus-4-8", "claude-opus-4-7"}

    def __init__(self, settings: dict[str, Any] | None = None):
        self.settings = settings or _load_settings()
        cfg = self.settings.get("llm", {})
        self.provider = cfg.get("provider", "anthropic")
        self.model = cfg.get("model", "claude-opus-4-8")
        self.max_tokens = cfg.get("max_tokens", 8192)
        self.temperature = cfg.get("temperature", 0.7)
        self.timeout = cfg.get("timeout", 120)
        self.batch_poll_interval = cfg.get("batch_poll_interval", 15)
        self.batch_max_wait = cfg.get("batch_max_wait", 3600)
        self._client = self._init_client()

    def _init_client(self):
        if self.provider == "anthropic":
            try:
                import anthropic
                return anthropic.Anthropic()
            except ImportError:
                raise ImportError("Install anthropic: pip install anthropic")
        elif self.provider == "openai":
            try:
                import openai
                return openai.OpenAI()
            except ImportError:
                raise ImportError("Install openai: pip install openai")
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    # ── Single-request path ───────────────────────────────────────────────────

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=4, max=30),
        retry=retry_if_exception_type(Exception),
    )
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Call the LLM and return the raw text response."""
        if self.provider == "anthropic":
            kwargs: dict = dict(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            if self.model not in self._NO_TEMPERATURE_MODELS:
                kwargs["temperature"] = self.temperature
            response = self._client.messages.create(**kwargs)
            return response.content[0].text

        elif self.provider == "openai":
            response = self._client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                timeout=self.timeout,
            )
            return response.choices[0].message.content

        raise ValueError(f"Unknown provider: {self.provider}")

    def complete_with_parse(
        self, system_prompt: str, user_prompt: str
    ) -> tuple[str, dict[str, Any]]:
        """Call the LLM and return (markdown_text, parsed_json)."""
        raw = self.complete(system_prompt, user_prompt)
        return self._extract_markdown(raw), self._extract_json(raw)

    # ── Batch path ────────────────────────────────────────────────────────────

    def complete_batch(
        self,
        requests: list[tuple[str, str]],
    ) -> list[str]:
        """Submit N independent (system_prompt, user_prompt) pairs as one batch.

        Anthropic: uses the Message Batches API — async, ~50 % cheaper, and
        keeps N calls from hammering the per-minute token rate limit.
        OpenAI: falls back to sequential calls (no file-based batch needed here).

        Returns a list of raw response strings in the same order as *requests*.
        """
        if not requests:
            return []
        if len(requests) == 1:
            sys_p, usr_p = requests[0]
            return [self.complete(sys_p, usr_p)]

        if self.provider == "anthropic":
            return self._anthropic_batch(requests)

        # OpenAI sequential fallback
        return [self.complete(sys_p, usr_p) for sys_p, usr_p in requests]

    def complete_with_parse_batch(
        self,
        requests: list[tuple[str, str]],
    ) -> list[tuple[str, dict[str, Any]]]:
        """Batch version of complete_with_parse.

        Returns a list of (markdown, json_data) tuples in input order.
        """
        raws = self.complete_batch(requests)
        return [(self._extract_markdown(r), self._extract_json(r)) for r in raws]

    def _anthropic_batch(self, requests: list[tuple[str, str]]) -> list[str]:
        """Submit requests to the Anthropic Message Batches API and poll until done."""
        from rich.console import Console
        _con = Console()

        # Build the batch request list
        batch_requests = []
        for i, (sys_p, usr_p) in enumerate(requests):
            params: dict = dict(
                model=self.model,
                max_tokens=self.max_tokens,
                system=sys_p,
                messages=[{"role": "user", "content": usr_p}],
            )
            if self.model not in self._NO_TEMPERATURE_MODELS:
                params["temperature"] = self.temperature
            batch_requests.append({"custom_id": f"req-{i}", "params": params})

        _con.print(f"[cyan]  Submitting batch of {len(batch_requests)} requests...[/cyan]")
        try:
            batch = self._client.messages.batches.create(requests=batch_requests)
        except Exception as exc:
            _con.print(f"[yellow]  Batch API unavailable ({exc}), falling back to sequential.[/yellow]")
            return [self.complete(sys_p, usr_p) for sys_p, usr_p in requests]

        batch_id = batch.id
        _con.print(f"[cyan]  Batch {batch_id} submitted — polling every {self.batch_poll_interval}s[/cyan]")

        # Poll until the batch ends
        elapsed = 0
        interval = self.batch_poll_interval
        while elapsed < self.batch_max_wait:
            time.sleep(interval)
            elapsed += interval
            interval = min(interval * 1.5, 60)  # gentle exponential back-off, cap 60 s

            batch = self._client.messages.batches.retrieve(batch_id)
            counts = batch.request_counts
            _con.print(
                f"[dim]  [{elapsed:.0f}s] processing={counts.processing} "
                f"succeeded={counts.succeeded} errored={counts.errored}[/dim]"
            )
            if batch.processing_status == "ended":
                break
        else:
            raise TimeoutError(
                f"Batch {batch_id} did not finish within {self.batch_max_wait}s. "
                "Increase batch_max_wait in config/settings.yaml."
            )

        # Collect results — they arrive in arbitrary order, sort by custom_id index
        results: dict[int, str] = {}
        errors: list[str] = []
        for item in self._client.messages.batches.results(batch_id):
            idx = int(item.custom_id.split("-")[1])
            if item.result.type == "succeeded":
                results[idx] = item.result.message.content[0].text
            else:
                errors.append(f"req-{idx}: {item.result.error}")

        if errors:
            raise RuntimeError(
                f"Batch {batch_id} had {len(errors)} failed request(s): {'; '.join(errors)}"
            )

        return [results[i] for i in range(len(requests))]

    # ── Shared parsing helpers ────────────────────────────────────────────────

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        """Extract the first ```json ... ``` block from text.

        Falls back to a truncation-recovery path when the LLM response was cut
        off before the closing ``` (e.g. max_tokens reached mid-JSON).
        """
        # Fast path: well-formed closed block
        pattern = r"```json\s*([\s\S]*?)```"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Fallback 1: unclosed ```json block (response truncated)
        open_match = re.search(r"```json\s*", text, re.IGNORECASE)
        if open_match:
            fragment = text[open_match.end():].strip()
            # Try parsing as-is first
            try:
                return json.loads(fragment)
            except json.JSONDecodeError:
                pass
            # Try closing open arrays/objects to recover partial JSON
            recovered = LLMClient._close_json(fragment)
            if recovered:
                return recovered

        # Fallback 2: raw text is JSON
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            return {}

    @staticmethod
    def _close_json(fragment: str) -> dict[str, Any]:
        """Recover truncated JSON by scanning backward to the last complete value.

        Tries each position where a } or ] closes something, appends the
        minimum brackets needed to balance, and attempts json.loads.
        Stops at the first successful parse (longest valid prefix wins).
        """
        # Collect end-of-value positions backward (only } and ] can end a complete value)
        candidates = [m.start() + 1 for m in re.finditer(r"[}\]]", fragment)]
        for end in reversed(candidates):
            candidate = fragment[:end].rstrip(",").rstrip()
            depth_obj = candidate.count("{") - candidate.count("}")
            depth_arr = candidate.count("[") - candidate.count("]")
            if depth_obj < 0 or depth_arr < 0:
                continue
            closing = "]" * depth_arr + "}" * depth_obj
            try:
                result = json.loads(candidate + closing)
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                continue
        return {}

    @staticmethod
    def _extract_markdown(text: str) -> str:
        """Return the text minus any ```json``` blocks."""
        cleaned = re.sub(r"```json\s*[\s\S]*?```", "", text, flags=re.IGNORECASE)
        return cleaned.strip()
