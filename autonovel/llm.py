#!/usr/bin/env python3
"""Shared Anthropic client helpers for autonovel."""

from __future__ import annotations

import time
from datetime import datetime
from hashlib import sha1

import httpx

from autonovel.config import get_settings


class AnthropicClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def complete(
        self,
        *,
        model: str,
        system: str,
        prompt: str,
        max_tokens: int,
        temperature: float,
        beta: str | None = None,
    ) -> str:
        if not self.settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set in .env or the environment")

        headers = {
            "x-api-key": self.settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        resolved_beta = beta if beta is not None else self.settings.anthropic_beta
        if resolved_beta:
            headers["anthropic-beta"] = resolved_beta

        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        self._dump_prompt(model=model, system=system, prompt=prompt)

        last_error: Exception | None = None
        for attempt in range(1, self.settings.llm_max_retries + 1):
            try:
                response = httpx.post(
                    f"{self.settings.anthropic_api_base_url}/v1/messages",
                    headers=headers,
                    json=payload,
                    timeout=self.settings.llm_timeout_seconds,
                )
                response.raise_for_status()
                return response.json()["content"][0]["text"]
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                last_error = exc
                if not self._should_retry(exc) or attempt >= self.settings.llm_max_retries:
                    break
                time.sleep(self.settings.llm_retry_backoff_seconds * attempt)

        assert last_error is not None
        raise RuntimeError(f"Anthropic request failed: {last_error}") from last_error

    def _dump_prompt(self, *, model: str, system: str, prompt: str):
        if not self.settings.debug_prompts_enabled:
            return
        self.settings.debug_prompts_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        digest = sha1(f"{model}\n{system}\n{prompt}".encode("utf-8")).hexdigest()[:10]
        safe_model = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in model)
        path = self.settings.debug_prompts_dir / f"{timestamp}_{safe_model}_{digest}.md"
        path.write_text(
            f"# LLM Prompt Debug\n\n"
            f"- model: `{model}`\n"
            f"- created_at: `{timestamp}`\n\n"
            f"## System\n\n{system}\n\n"
            f"## User Prompt\n\n{prompt}\n",
            encoding="utf-8",
        )

    @staticmethod
    def _should_retry(exc: Exception) -> bool:
        if isinstance(exc, httpx.TimeoutException):
            return True
        if isinstance(exc, httpx.HTTPStatusError):
            status_code = exc.response.status_code
            return status_code == 429 or status_code >= 500
        return False
