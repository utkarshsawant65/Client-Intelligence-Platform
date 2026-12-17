"""Rubric-based quality judge for finished briefings (evaluation only; not part of the briefing pipeline).

  python -m evals.judge            # scores every run in evals/matrix.yaml that has saved outputs

Scores usefulness for the rep (trigger focus, actionability, evidence use, clarity, honesty) from 1 to 5, with a quote
from the briefing for each score. Factual accuracy is checked elsewhere (L1/L2/L3 + number grounding). The judge has
NOT been validated against human ratings, and the report says so.
"""
import json
import sys
from pathlib import Path

import yaml

from src.config import OUTPUTS_DIR, ROOT
from src.planner import load_triggers
from src.prompts import load_prompt

CRITERIA = ["trigger_focus", "actionability", "evidence_use", "clarity", "honesty"]
SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {"type": "array", "items": {
            "type": "object",
            "properties": {"criterion": {"type": "string", "enum": CRITERIA}, "score": {"type": "integer"},
                           "quote": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["criterion", "score", "quote", "reason"], "additionalProperties": False}},
        "strongest_point": {"type": "string"}, "biggest_gap": {"type": "string"}},
    "required": ["scores", "strongest_point", "biggest_gap"], "additionalProperties": False,
}


def judge_briefing(llm, briefing: str, trigger: str, rep_context: str) -> dict:
    prompt = load_prompt("judge")
    t = load_triggers()["triggers"][trigger]
    user = json.dumps({"trigger": trigger, "rep_is_asking": t["ask"], "rep_context": rep_context or "",
                       "briefing": _without_data_gaps(briefing)}, indent=1)
    resp = llm.call("judge", prompt.text, user, SCHEMA)
    raw = resp.json()
    scores = {s["criterion"]: s for s in raw.get("scores", [])
              if s.get("criterion") in CRITERIA and 1 <= int(s.get("score", 0)) <= 5}
    return {"scores": scores, "missing": [c for c in CRITERIA if c not in scores],
            "average": round(sum(s["score"] for s in scores.values()) / len(scores), 2) if scores else None,
            "strongest_point": raw.get("strongest_point", ""), "biggest_gap": raw.get("biggest_gap", ""),
            "prompt_version": prompt.version, "prompt_sha": prompt.sha, "model": resp.model,
            "cost_usd": resp.cost_usd, "validated_against_humans": False}


def _without_data_gaps(briefing: str) -> str:
    """The judge rates the narrative; the code-generated data-gaps section is not the writer's work."""
    return briefing.split("\n## Data gaps and confidence")[0]


def judge_runs(llm, runs: list[dict], out_root: Path = OUTPUTS_DIR,
               report_path: Path = ROOT / "evals" / "quality.md") -> str:
    from src import db
    from src.tools.resolve_client import resolve_client
    clients, rows = db.load().clients, []
    for spec in runs:
        cid = resolve_client(spec["client"], clients).client_id
        folder = out_root / f"{cid}_{spec['trigger']}"
        if not (folder / "briefing.md").exists():
            continue
        result = judge_briefing(llm, (folder / "briefing.md").read_text(encoding="utf-8"), spec["trigger"],
                                spec.get("rep_context", ""))
        (folder / "quality.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append((cid, spec["trigger"], result))
        print(f"{cid} {spec['trigger']}: {result['average']}")
    report = _report(rows)
    report_path.write_text(report, encoding="utf-8")
    return report


def _report(rows) -> str:
    head = "| Client | Trigger | " + " | ".join(CRITERIA) + " | Average | Biggest gap (judge) |"
    lines = ["# Briefing quality (rubric judge)", "",
             "Model-as-judge scores of usefulness for the rep, 1–5 per criterion, each justified with a quote from "
             "the briefing (see `outputs/<run>/quality.json`). **Indicative only: scores are not validated "
             "against human ratings**, and model judges can favour some styles. Factual accuracy is measured "
             "separately in `evals/results.md`.", "", head, "|" + "---|" * (len(CRITERIA) + 4)]
    for cid, trigger, r in rows:
        cells = [str(r["scores"][c]["score"]) if c in r["scores"] else "—" for c in CRITERIA]
        lines.append(f"| {cid} | {trigger} | " + " | ".join(cells) + f" | {r['average']} | {r['biggest_gap']} |")
    if rows:
        means = [sum(r["scores"][c]["score"] for _, _, r in rows if c in r["scores"]) /
                 max(1, sum(c in r["scores"] for _, _, r in rows)) for c in CRITERIA]
        lines.append("| **Mean** | | " + " | ".join(f"**{m:.1f}**" for m in means) +
                     f" | **{sum(r['average'] for _, _, r in rows) / len(rows):.2f}** | |")
        if rows[0][2].get("prompt_version"):
            lines += ["", f"Judge prompt v{rows[0][2]['prompt_version']} ({rows[0][2]['prompt_sha']}), model "
                          f"`{rows[0][2]['model']}`, total cost ${sum(r['cost_usd'] for _, _, r in rows):.2f}."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    import argparse
    import os
    from src.cli import _load_dotenv
    p = argparse.ArgumentParser()
    p.add_argument("--matrix", type=Path, default=ROOT / "evals" / "matrix.yaml")
    p.add_argument("--report", type=Path, default=ROOT / "evals" / "quality.md")
    args = p.parse_args(argv)
    _load_dotenv(ROOT / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("The judge uses Claude: set ANTHROPIC_API_KEY.")
        return 2
    from src.llm import AnthropicLLM
    runs = yaml.safe_load(args.matrix.read_text(encoding="utf-8"))["runs"]
    judge_runs(AnthropicLLM(), runs, report_path=args.report)
    print(f"Wrote {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
