"""LLM backends.

Three ways to give the agents a language model; all share the same tiny interface
(`complete(system, user) -> str`) and all count tokens so the experiment can report
cost per repaired bug:

  anthropic        Claude through the Anthropic API         (env ANTHROPIC_API_KEY)
  openai           any OpenAI-compatible endpoint           (env OPENAI_API_KEY or --api-key-env)
                   - OpenAI, Google Gemini, Groq, Together ...
                   - Ollama running locally (free, no key): base_url http://localhost:11434/v1
  scripted         canned replies, used by the unit tests

With no LLM at all the agents fall back to deterministic rule-based versions
(AST analysis + patch templates), so the framework always runs offline.
"""
from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Sequence


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0

    def snapshot(self) -> "Usage":
        return Usage(self.calls, self.input_tokens, self.output_tokens, self.seconds)

    def minus(self, other: "Usage") -> "Usage":
        return Usage(self.calls - other.calls, self.input_tokens - other.input_tokens,
                     self.output_tokens - other.output_tokens, self.seconds - other.seconds)

    def cost(self, price_in: float = 0.0, price_out: float = 0.0) -> float:
        """Cost in dollars, given prices per 1M tokens (take them from your provider's price list)."""
        return (self.input_tokens * price_in + self.output_tokens * price_out) / 1_000_000


class LLMError(RuntimeError):
    pass


def _is_rate_limit(exc: Exception) -> bool:
    t = str(exc).lower()
    return any(k in t for k in ("429", "rate limit", "rate_limit", "quota", "resource_exhausted", "overloaded"))


def _is_fatal(exc: Exception) -> bool:
    t = str(exc).lower()
    if _is_rate_limit(exc):
        return False
    return any(k in t for k in ("401", "403", "api key not valid", "invalid api key", "invalid x-api-key",
                                "permission denied", "unauthenticated", "authentication"))


class LLM(ABC):
    name = "llm"

    def __init__(self) -> None:
        self.usage = Usage()

    @abstractmethod
    def _call(self, system: str, user: str, max_tokens: int, temperature: float | None) -> tuple[str, int, int]:
        """Return (text, input_tokens, output_tokens)."""

    def complete(self, system: str, user: str, max_tokens: int = 3000,
                 temperature: float | None = None, retries: int = 6) -> str:
        last: Exception | None = None
        for attempt in range(retries):
            start = time.perf_counter()
            try:
                text, tin, tout = self._call(system, user, max_tokens, temperature)
            except Exception as exc:  # rate limits, timeouts, 5xx ...
                last = exc
                if _is_fatal(exc):  # wrong/deleted key, no permission: retrying cannot help
                    raise LLMError(f"{self.name}: {exc}") from exc
                if attempt < retries - 1:
                    # rate limit (429): wait 15s, 30s, 60s, 120s ...; other errors: short waits
                    wait = min(15 * 2 ** attempt, 120) if _is_rate_limit(exc) else min(2 ** attempt * 2, 20)
                    time.sleep(wait)
                continue
            self.usage.calls += 1
            self.usage.input_tokens += tin
            self.usage.output_tokens += tout
            self.usage.seconds += time.perf_counter() - start
            return text
        raise LLMError(f"{self.name}: LLM call failed after {retries} attempts: {last}")


class AnthropicLLM(LLM):
    def __init__(self, model: str = "claude-haiku-5-5", api_key: str | None = None) -> None:
        super().__init__()
        import anthropic
        self.model = model
        self.name = f"anthropic:{model}"
        self.client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))

    def _call(self, system, user, max_tokens, temperature):
        kwargs = dict(model=self.model, max_tokens=max_tokens, system=system,
                      messages=[{"role": "user", "content": user}])
        if temperature is not None:
            kwargs["temperature"] = temperature
        resp = self.client.messages.create(**kwargs)
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        return text, resp.usage.input_tokens, resp.usage.output_tokens


class OpenAICompatLLM(LLM):
    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None,
                 api_key_env: str = "OPENAI_API_KEY") -> None:
        super().__init__()
        import openai
        self.model = model
        self.name = f"openai-compat:{model}"
        key = api_key or os.environ.get(api_key_env) or "not-needed"  # Ollama ignores the key
        self.client = openai.OpenAI(base_url=base_url, api_key=key)

    def _call(self, system, user, max_tokens, temperature):
        kwargs = dict(model=self.model,
                      messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        if temperature is not None:
            kwargs["temperature"] = temperature
        try:
            resp = self.client.chat.completions.create(max_tokens=max_tokens, **kwargs)
        except Exception as exc:  # some newer models want max_completion_tokens instead
            if "max_completion_tokens" not in str(exc):
                raise
            resp = self.client.chat.completions.create(max_completion_tokens=max_tokens, **kwargs)
        text = resp.choices[0].message.content or ""
        usage = getattr(resp, "usage", None)
        return text, getattr(usage, "prompt_tokens", 0) or 0, getattr(usage, "completion_tokens", 0) or 0


class ScriptedLLM(LLM):
    """Returns canned replies (list consumed in order, or a function of the prompt). For tests."""
    name = "scripted"

    def __init__(self, replies: Sequence[str] | Callable[[str, str], str]) -> None:
        super().__init__()
        self._replies = replies
        self._i = 0
        self.prompts: list[tuple[str, str]] = []

    def _call(self, system, user, max_tokens, temperature):
        self.prompts.append((system, user))
        if callable(self._replies):
            text = self._replies(system, user)
        else:
            text = self._replies[min(self._i, len(self._replies) - 1)]
            self._i += 1
        return text, max(1, len(system + user) // 4), max(1, len(text) // 4)


# Ready-made endpoints for the OpenAI-compatible backend.
PRESETS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "ollama": ("http://localhost:11434/v1", "OLLAMA_API_KEY"),
    "openai": (None, "OPENAI_API_KEY"),
}


def make_llm(provider: str | None, model: str | None = None, base_url: str | None = None,
             api_key_env: str | None = None) -> LLM | None:
    """provider: None/'offline' -> no LLM (rule-based agents); 'anthropic'; or a PRESETS key / 'openai'."""
    if provider in (None, "", "offline", "none"):
        return None
    if provider == "anthropic":
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise ValueError("ANTHROPIC_API_KEY is not set (get a key at console.anthropic.com)")
        return AnthropicLLM(model or "claude-haiku-5-5")
    if provider not in PRESETS:
        raise ValueError(f"unknown provider {provider!r}; choose offline, anthropic, {', '.join(PRESETS)}")
    default_url, default_env = PRESETS[provider]
    if not model:
        raise ValueError(f"--model is required for provider {provider!r}")
    env = api_key_env or default_env
    if provider != "ollama" and not os.environ.get(env):
        raise ValueError(f"environment variable {env} is not set (it must hold your {provider} API key)")
    return OpenAICompatLLM(model, base_url or default_url, api_key_env=api_key_env or default_env)
