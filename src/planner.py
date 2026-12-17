"""Plan = config (required analyses, emphasis, sections per trigger) + optional additions chosen by the LLM.

The LLM can only add analyses from the trigger's `optional` list, each with a logged reason. It cannot drop required
ones. Without an LLM the plan is the config alone.
"""
import json
from functools import lru_cache

import yaml
from pydantic import BaseModel, Field

from src.config import CONFIG_DIR
from src.prompts import load_prompt

SCHEMA = {
    "type": "object",
    "properties": {
        "added_analyses": {"type": "array", "items": {
            "type": "object", "properties": {"name": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["name", "reason"], "additionalProperties": False}},
        "emphasis": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["added_analyses", "emphasis"], "additionalProperties": False,
}


class Plan(BaseModel):
    trigger: str
    label: str
    ask: str
    analyses: list[str]
    added: list[dict] = Field(default_factory=list)       # [{name, reason}] chosen by the planner LLM
    rejected: list[dict] = Field(default_factory=list)    # planner suggestions that were not allowed
    emphasis: list[str]
    sections: list[str]


@lru_cache(maxsize=1)
def load_triggers() -> dict:
    return yaml.safe_load((CONFIG_DIR / "triggers.yaml").read_text(encoding="utf-8"))


def triggers() -> list[str]:
    return list(load_triggers()["triggers"])


def make_plan(trigger: str, rep_context: str = "", llm=None, trace=None) -> Plan:
    cfg = load_triggers()
    if trigger not in cfg["triggers"]:
        raise ValueError(f"Unknown trigger '{trigger}'. Known: {', '.join(cfg['triggers'])}")
    t = cfg["triggers"][trigger]
    base = list(dict.fromkeys(cfg.get("always", []) + t["required"]))
    plan = Plan(trigger=trigger, label=t.get("label", trigger), ask=t["ask"], analyses=base,
                emphasis=list(t["emphasis"]), sections=list(t["sections"]))
    if llm is not None and t.get("optional"):
        _apply_llm(plan, t, cfg["analyses"], rep_context, llm, trace)
    return plan


def _apply_llm(plan, t, catalogue, rep_context, llm, trace):
    prompt = load_prompt("planner")
    user = json.dumps({"trigger": plan.trigger, "rep_is_asking": plan.ask, "rep_context": rep_context or "",
                       "required_analyses": plan.analyses,
                       "optional_analyses": {n: catalogue[n] for n in t["optional"]},
                       "default_emphasis": plan.emphasis}, indent=2)
    with trace.span("llm", "planner", prompt_version=prompt.version, prompt_sha=prompt.sha) as rec:
        resp = llm.call("planner", prompt.text, user, SCHEMA)
        trace.llm(rec, resp)
    out = resp.json()
    for item in out.get("added_analyses", []):
        ok = item.get("name") in t["optional"] and item["name"] not in plan.analyses
        (plan.added if ok else plan.rejected).append(item)
        if ok:
            plan.analyses.append(item["name"])
    plan.emphasis += [e for e in out.get("emphasis", [])[:3] if e]
