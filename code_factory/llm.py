"""Minimal OpenRouter JSON client used by the code factory."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash-1017"
ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


class LLMError(RuntimeError):
    pass


class BudgetExceeded(LLMError):
    pass


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    unknown_cost: bool = False
    calls_detail: list = field(default_factory=list)

    def add(self, attempt: dict) -> None:
        self.calls += 1
        self.input_tokens += attempt.get("input_tokens") or 0
        self.output_tokens += attempt.get("output_tokens") or 0
        if isinstance(attempt.get("cost_usd"), (int, float)):
            self.cost_usd += float(attempt["cost_usd"])
        else:
            self.unknown_cost = True
        self.calls_detail.append({
            "model": attempt.get("reported_model"),
            "finish_reason": attempt.get("finish_reason"),
            "input_tokens": attempt.get("input_tokens"),
            "output_tokens": attempt.get("output_tokens"),
            "cost_usd": attempt.get("cost_usd"),
        })


class OpenRouterClient:
    def __init__(self, model: str = DEFAULT_MODEL, *, api_key_env: str = "OPENROUTER_API_KEY",
                 timeout: int = 240, max_tokens: int = 32768, temperature: float = 0.2,
                 retries: int = 2, reasoning: str = "disabled",
                 reasoning_effort: str | None = None,
                 max_cost_usd: float = 5.0, on_attempt=None):
        self.model = model
        self.endpoint = ENDPOINT
        self.api_key_env = api_key_env
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.retries = retries
        self.reasoning = reasoning
        # Resolved by code_factory.reasoning against the provider's advertised
        # capabilities. None keeps the historical behaviour: reasoning disabled.
        self.reasoning_effort = reasoning_effort
        self.max_cost_usd = float(max_cost_usd)
        self.on_attempt = on_attempt
        self.usage = Usage()

    def _body(self, system: str, user: str) -> dict:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
        }
        if self.reasoning_effort:
            body["reasoning"] = {"effort": self.reasoning_effort}
        elif self.reasoning == "disabled":
            body["reasoning"] = {"enabled": False}
        return body

    def complete_json(self, system: str, user: str) -> dict:
        key = os.environ.get(self.api_key_env)
        if not key:
            raise LLMError(f"{self.api_key_env} is not set")
        if self.usage.cost_usd >= self.max_cost_usd:
            raise BudgetExceeded(
                f"reported spend {self.usage.cost_usd:.6f} reached the "
                f"${self.max_cost_usd:.2f} ceiling")
        if self.usage.unknown_cost and self.usage.calls > 0:
            raise BudgetExceeded(
                "provider cost is unknown; refusing another call under a finite ceiling")
        body = self._body(system, user)
        raw = json.dumps(body).encode("utf-8")
        last_error = "unknown"
        for attempt_index in range(self.retries + 1):
            request = urllib.request.Request(
                self.endpoint, data=raw,
                headers={"Authorization": f"Bearer {key}",
                         "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    envelope = json.load(response)
            except urllib.error.HTTPError as exc:
                last_error = f"HTTP {exc.code}"
                if exc.code in (429, 500, 502, 503, 504) and attempt_index < self.retries:
                    time.sleep(2 * (attempt_index + 1))
                    continue
                raise LLMError(last_error) from exc
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt_index < self.retries:
                    time.sleep(2 * (attempt_index + 1))
                    continue
                raise LLMError(last_error) from exc
            choice = (envelope.get("choices") or [{}])[0]
            content = ((choice.get("message") or {}).get("content") or "").strip()
            if choice.get("finish_reason") != "stop":
                last_error = f"finish_reason={choice.get('finish_reason')}"
                if attempt_index < self.retries:
                    continue
                raise LLMError(last_error)
            if content.startswith("```"):
                content = content.strip("`")
                if content.lower().startswith("json"):
                    content = content[4:]
                content = content.strip()
            parsed = None
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError as exc:
                last_error = f"invalid JSON: {exc}"
                if attempt_index < self.retries:
                    continue
                raise LLMError(last_error) from exc
            usage = envelope.get("usage") or {}
            attempt = {
                "reported_model": envelope.get("model"),
                "finish_reason": choice.get("finish_reason"),
                "input_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens"),
                "cost_usd": usage.get("cost"),
            }
            self.usage.add(attempt)
            if self.on_attempt:
                self.on_attempt(attempt, self.usage)
            if self.usage.cost_usd > self.max_cost_usd:
                raise BudgetExceeded(
                    f"reported spend {self.usage.cost_usd:.6f} exceeded the "
                    f"${self.max_cost_usd:.2f} ceiling")
            if not isinstance(parsed, dict):
                raise LLMError("model returned non-object JSON")
            return parsed
        raise LLMError(last_error)


class FakeClient:
    """Deterministic client for offline tests: returns queued objects."""
    def __init__(self, responses: list[dict]):
        self.responses = list(responses)
        self.calls = 0
        self.usage = Usage()

    def complete_json(self, system: str, user: str) -> dict:
        if not self.responses:
            raise LLMError("fake client exhausted")
        self.calls += 1
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value
