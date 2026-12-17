"""Thin wrapper around the Anthropic API, plus a scripted fake for tests.

Claude Opus 5.5: no temperature/top_p/top_k (400), no disabled thinking; depth is set with output_config.effort.
JSON steps use structured outputs (output_config.format). Refusals use server-side fallbacks.
"""
import json
import os
import re
import time
import urllib.request
from dataclasses import dataclass
from typing import Callable

from src.config import EFFORT, LLM_FALLBACK, MAX_TOKENS, MODEL, OLLAMA_HOST, OLLAMA_MODEL, PRICING_PER_MTOK

FALLBACK_BETA = "server-side-fallback-2026-07-01"
THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResponse:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: int = 0
    model: str = ""

    def json(self) -> dict:
        return json.loads(self.text)


def cost(model: str, input_tokens: int, output_tokens: int) -> float:
    p = PRICING_PER_MTOK.get(model)
    return 0.0 if not p else round((input_tokens * p["input"] + output_tokens * p["output"]) / 1e6, 6)


class AnthropicLLM:
    def __init__(self, model: str = MODEL, client=None):
        import anthropic
        self.model = model
        self.client = client or anthropic.Anthropic()

    def call(self, step: str, system: str, user: str, schema: dict | None = None) -> LLMResponse:
        output_config = {"effort": EFFORT[step]}
        if schema:
            output_config["format"] = {"type": "json_schema", "schema": schema}
        start = time.perf_counter()
        resp = self.client.beta.messages.create(
            model=self.model, max_tokens=MAX_TOKENS[step], system=system,
            messages=[{"role": "user", "content": user}], output_config=output_config,
            betas=[FALLBACK_BETA], fallbacks="default")
        if resp.stop_reason == "refusal":
            raise LLMError(f"{step}: model refused ({getattr(resp, 'stop_details', None)})")
        if resp.stop_reason == "max_tokens":
            raise LLMError(f"{step}: output truncated at max_tokens")
        text = "".join(b.text for b in resp.content if b.type == "text").strip()
        u = resp.usage
        return LLMResponse(text=text, input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                           cost_usd=cost(resp.model, u.input_tokens, u.output_tokens),
                           latency_ms=int((time.perf_counter() - start) * 1000), model=resp.model)


class OllamaLLM:
    """Local model via Ollama's HTTP API (stdlib only). Used as a fallback, or alone when no Claude key is set.
    Structured outputs use Ollama's `format` JSON schema. Reasoning models' <think> blocks are stripped."""

    def __init__(self, model: str = OLLAMA_MODEL, host: str = OLLAMA_HOST, timeout: int = 600):
        self.model, self.host, self.timeout = model, host.rstrip("/"), timeout

    def available(self) -> bool:
        try:
            names = {m["name"] for m in self._get("/api/tags").get("models", [])}
        except Exception:
            return False
        return self.model in names or f"{self.model}:latest" in names

    def call(self, step: str, system: str, user: str, schema: dict | None = None) -> LLMResponse:
        payload = {"model": self.model, "stream": False, "options": {"temperature": 0},
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if schema:
            payload["format"] = schema
        start = time.perf_counter()
        out = self._post("/api/chat", payload)
        text = THINK.sub("", out.get("message", {}).get("content", "")).strip()
        return LLMResponse(text=text, input_tokens=out.get("prompt_eval_count", 0),
                           output_tokens=out.get("eval_count", 0), cost_usd=0.0,
                           latency_ms=int((time.perf_counter() - start) * 1000), model=f"ollama:{self.model}")

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(self.host + path, timeout=5) as r:
            return json.loads(r.read())

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(self.host + path, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read())


class FallbackLLM:
    """Try the primary model; on any failure use the fallback if it is reachable. Every switch is recorded."""

    def __init__(self, primary, fallback):
        self.primary, self.fallback = primary, fallback
        self.model = primary.model
        self.events: list[dict] = []

    def reset(self) -> None:
        self.events = []

    def call(self, step: str, system: str, user: str, schema: dict | None = None) -> LLMResponse:
        try:
            return self.primary.call(step, system, user, schema)
        except Exception as exc:
            if not getattr(self.fallback, "available", lambda: True)():
                raise
            self.events.append({"step": step, "error": f"{type(exc).__name__}: {exc}",
                                "served_by": self.fallback.model})
            return self.fallback.call(step, system, user, schema)


CLAUDE_WITH_FALLBACK = "Claude Opus 5.5 (local fallback if down)"
CLAUDE_ONLY = "Claude Opus 5.5 only"
LOCAL_PREFIX = "Local: "


def ollama_models(host: str = OLLAMA_HOST) -> list[str]:
    """Installed Ollama models (':latest' dropped); empty when Ollama is not running."""
    try:
        tags = OllamaLLM(host=host)._get("/api/tags").get("models", [])
    except Exception:
        return []
    return [m["name"].removesuffix(":latest") for m in tags]


def model_options(has_claude_key: bool, local_models: list[str]) -> list[str]:
    claude = [CLAUDE_WITH_FALLBACK, CLAUDE_ONLY] if has_claude_key else []
    return claude + [LOCAL_PREFIX + m for m in local_models]


def llm_for(option: str):
    """Build the model chain for a UI choice."""
    if option == CLAUDE_WITH_FALLBACK:
        return FallbackLLM(AnthropicLLM(), OllamaLLM())
    if option == CLAUDE_ONLY:
        return AnthropicLLM()
    if option.startswith(LOCAL_PREFIX):
        return OllamaLLM(model=option.removeprefix(LOCAL_PREFIX))
    raise ValueError(f"Unknown model option: {option}")


def make_llm():
    """Claude (with a local Ollama fallback if reachable); or Ollama alone when no Claude key is set; or None."""
    local = OllamaLLM()
    if os.environ.get("ANTHROPIC_API_KEY"):
        primary = AnthropicLLM()
        return FallbackLLM(primary, local) if LLM_FALLBACK == "ollama" else primary
    return local if LLM_FALLBACK == "ollama" and local.available() else None


class FakeLLM:
    """Scripted responses per step for tests: a string, a dict (returned as JSON) or a callable(user)->str|dict."""

    def __init__(self, responses: dict[str, object]):
        self.responses = responses
        self.calls: list[dict] = []
        self.model = "fake"

    def call(self, step: str, system: str, user: str, schema: dict | None = None) -> LLMResponse:
        self.calls.append({"step": step, "system": system, "user": user, "schema": schema})
        r = self.responses[step]
        if isinstance(r, list):
            r = r.pop(0) if len(r) > 1 else r[0]
        if isinstance(r, Callable):
            r = r(user)
        text = json.dumps(r) if isinstance(r, dict) else r
        return LLMResponse(text=text, input_tokens=len(user) // 4, output_tokens=len(text) // 4, model="fake")
