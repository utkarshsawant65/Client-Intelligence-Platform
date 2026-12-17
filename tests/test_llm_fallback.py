"""Model fallback chain: Claude -> local Ollama -> (pipeline) code-only briefing."""
import json

import pytest

from src import db
from src.llm import FakeLLM, FallbackLLM, OllamaLLM
from src.pipeline import Request, run
from tests.test_pipeline import fake_writer


class Broken:
    model = "claude-test"

    def call(self, *a, **k):
        raise ConnectionError("Claude unreachable")


class Healthy(FakeLLM):
    def available(self):
        return True


def test_fallback_used_only_when_primary_fails():
    ok = FallbackLLM(FakeLLM({"writer": "primary text"}), Healthy({"writer": "local text"}))
    assert ok.call("writer", "s", "u").text == "primary text" and ok.events == []
    fb = FallbackLLM(Broken(), Healthy({"writer": "local text"}))
    assert fb.call("writer", "s", "u").text == "local text"
    assert fb.events == [{"step": "writer", "error": "ConnectionError: Claude unreachable", "served_by": "fake"}]


def test_no_fallback_available_raises_the_original_error():
    class Down(FakeLLM):
        def available(self):
            return False
    with pytest.raises(ConnectionError):
        FallbackLLM(Broken(), Down({})).call("writer", "s", "u")


def test_ollama_response_parsing(monkeypatch):
    llm = OllamaLLM(model="llama3.2")
    sent = {}

    def fake_post(path, payload):
        sent.update(payload)
        return {"message": {"content": "<think>hmm</think>\n{\"ok\": true}"}, "prompt_eval_count": 120,
                "eval_count": 30}
    monkeypatch.setattr(llm, "_post", fake_post)
    resp = llm.call("planner", "system", "user", schema={"type": "object"})
    assert resp.json() == {"ok": True}                                   # reasoning tags stripped
    assert (resp.input_tokens, resp.output_tokens, resp.cost_usd) == (120, 30, 0.0)
    assert resp.model == "ollama:llama3.2" and sent["format"] == {"type": "object"} and sent["stream"] is False


def test_ollama_unavailable_when_server_down(monkeypatch):
    llm = OllamaLLM(model="llama3.2", host="http://127.0.0.1:9")
    assert llm.available() is False


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_pipeline_uses_local_model_and_says_so(tmp_path):
    local = Healthy({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(),
                     "verifier_l2": {"verdicts": []}})
    result = run(Request(client="C001", trigger="renewal"), FallbackLLM(Broken(), local), out_root=tmp_path)
    briefing = (result.out_dir / "briefing.md").read_text(encoding="utf-8")
    evidence = json.loads((result.out_dir / "evidence.json").read_text(encoding="utf-8"))
    assert evidence["verifier"]["writer_mode"] == "llm" and len(evidence["model_fallbacks"]) == 3
    assert "local fallback model" in briefing and "Current ARR is €752,000" in briefing


# --- model choice for the UI ---------------------------------------------------------------------
from src.llm import AnthropicLLM, CLAUDE_ONLY, CLAUDE_WITH_FALLBACK, llm_for, model_options


def test_model_options_reflect_what_is_available():
    assert model_options(True, ["llama3.2"]) == [CLAUDE_WITH_FALLBACK, CLAUDE_ONLY, "Local: llama3.2"]
    assert model_options(False, ["llama3.2", "deepseek-r1"]) == ["Local: llama3.2", "Local: deepseek-r1"]
    assert model_options(False, []) == []


def test_llm_for_builds_the_chosen_chain(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    chained = llm_for(CLAUDE_WITH_FALLBACK)
    assert isinstance(chained, FallbackLLM) and isinstance(chained.primary, AnthropicLLM)
    assert isinstance(llm_for(CLAUDE_ONLY), AnthropicLLM)
    local = llm_for("Local: deepseek-r1")
    assert isinstance(local, OllamaLLM) and local.model == "deepseek-r1"


def test_ollama_models_empty_when_server_down():
    from src.llm import ollama_models
    assert ollama_models("http://127.0.0.1:9") == []
