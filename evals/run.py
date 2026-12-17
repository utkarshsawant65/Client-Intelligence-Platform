"""Run the evaluation matrix and write evals/results.md (including every failure).

  python -m evals.run            # real model (needs ANTHROPIC_API_KEY); outputs/ + evals/results.md
  python -m evals.run --offline  # scripted fake model: checks the harness end to end at zero cost
  python -m evals.run --only C007

Checks per run: L1/L3 clean on the published text, every number grounded in evidence.json, "Data gaps and
confidence" present, golden assertions from evals/matrix.yaml. Also records repairs, removals, L2 verdicts, cost, time.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import yaml

from evals.grounding import ungrounded_numbers
from src.config import OUTPUTS_DIR, ROOT
from src.pipeline import Request, run

EVALS = ROOT / "evals"


def main(argv=None) -> int:
    args = _args(argv)
    llm, out_root, results_path = _setup(args.offline)
    if llm is None:
        return 2
    runs = yaml.safe_load(args.matrix.read_text(encoding="utf-8"))["runs"]
    if args.only:
        runs = [r for r in runs if args.only.lower() in f"{r['client']} {r['trigger']}".lower()]
    rows = []
    for i, spec in enumerate(runs, 1):
        req = Request(client=spec["client"], trigger=spec["trigger"], rep_context=spec.get("rep_context", ""),
                      request_id=f"eval{i:02d}")
        try:
            result = run(req, llm, out_root=out_root, use_l2=not args.no_l2)
            rows.append(evaluate(spec, result))
        except Exception as exc:                       # a crash is a result too: record it, keep going
            rows.append({"spec": spec, "status": "crashed", "error": f"{type(exc).__name__}: {exc}", "checks": {}})
        print(_line(i, rows[-1]))
    results_path = args.results or results_path
    results_path.write_text(report(rows, llm, args), encoding="utf-8")
    print(f"\nWrote {results_path}")
    return 0 if all(_passed(r) for r in rows) else 1


def _args(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--offline", action="store_true", help="use a scripted fake model (no API calls)")
    p.add_argument("--only", help="run only cases whose '<client> <trigger>' contains this text")
    p.add_argument("--results", type=Path, help="write the report here instead of evals/results.md")
    p.add_argument("--matrix", type=Path, default=EVALS / "matrix.yaml", help="case file (default evals/matrix.yaml)")
    p.add_argument("--no-l2", action="store_true")
    return p.parse_args(argv)


def _setup(offline: bool):
    if offline:
        from evals.offline import offline_llm
        return offline_llm(), OUTPUTS_DIR / "_scratch", OUTPUTS_DIR / "_scratch" / "results_offline.md"
    from src.cli import _load_dotenv
    _load_dotenv(ROOT / ".env")
    from src.llm import make_llm
    llm = make_llm()
    if llm is None:
        print("No model available (set ANTHROPIC_API_KEY or run Ollama). Use --offline to test the harness.")
        return None, None, None
    return llm, OUTPUTS_DIR, EVALS / "results.md"


# --- checks ------------------------------------------------------------------------------------
def evaluate(spec: dict, result) -> dict:
    if result.status != "ok":
        return {"spec": spec, "status": result.status, "checks": {"resolved": (False, result.status)}}
    briefing = (result.out_dir / "briefing.md").read_text(encoding="utf-8")
    evidence = json.loads((result.out_dir / "evidence.json").read_text(encoding="utf-8"))
    v = evidence["verifier"]
    ungrounded = ungrounded_numbers(briefing, evidence)
    golden_failures = check_golden(spec.get("golden", {}), briefing, evidence)
    return {
        "spec": spec, "status": "ok", "out_dir": result.out_dir, "summary": result.summary,
        "checks": {
            "L1/L3 clean": (not v["final_rule_violations"], f"{len(v['final_rule_violations'])} left"),
            "numbers grounded": (not ungrounded, ", ".join(ungrounded) or "all grounded"),
            "data gaps section": ("## Data gaps and confidence" in briefing, ""),
            "golden": (not golden_failures, "; ".join(golden_failures) or "all passed"),
        },
        "verifier": {"first_draft_violations": len(v["rule_violations_first_draft"]),
                     "repaired": len(v["drafts"]) > 1, "removed_rules": len(v["removed"]),
                     "l2_removed": sum(1 for x in v["l2"] if x["action"] == "removed"),
                     "l2_questions": sum(1 for x in v["l2"] if x["action"] == "converted_to_question"),
                     "details": v["removed"] + v["l2"]},
    }


def check_golden(golden: dict, briefing: str, evidence: dict) -> list[str]:
    facts = {f"{f['tool_call_id'].split('#')[0]}.{f['key']}": f for f in evidence["facts"]}
    issues = {i["kind"] for i in evidence["data_quality"]["issues"]}
    fails = []
    for key in golden.get("must_show", []):
        f = facts.get(key)
        if f is None:
            fails.append(f"must_show {key}: fact not computed")
        elif f["display"] not in briefing:
            fails.append(f"must_show {key}: '{f['display']}' not in briefing")
    for key, want in golden.get("fact_equals", {}).items():
        got = facts.get(key, {}).get("value")
        if got != want:
            fails.append(f"fact_equals {key}: expected {want!r}, got {got!r}")
    fails += [f"fact_exists {k}: missing" for k in golden.get("fact_exists", []) if k not in facts]
    fails += [f"fact_absent {k}: present" for k in golden.get("fact_absent", []) if k in facts]
    fails += [f"issue {k}: not reported" for k in golden.get("issues", []) if k not in issues]
    if golden.get("min_questions") and _questions(briefing) < golden["min_questions"]:
        fails.append(f"min_questions {golden['min_questions']}: found {_questions(briefing)}")
    return fails


def _questions(briefing: str) -> int:
    section = briefing.split("## Questions for the rep")[-1].split("\n## ")[0] if "## Questions" in briefing else ""
    return sum(1 for line in section.splitlines() if line.startswith("- ") and "could be verified" not in line)


def _passed(row) -> bool:
    return row["status"] == "ok" and all(ok for ok, _ in row["checks"].values())


# --- report ------------------------------------------------------------------------------------
def _line(i, row) -> str:
    s = row["spec"]
    if row["status"] != "ok":
        return f"{i:2d} FAIL {s['client']} / {s['trigger']}: {row.get('error', row['status'])}"
    fails = [k for k, (ok, _) in row["checks"].items() if not ok]
    return f"{i:2d} {'PASS' if not fails else 'FAIL'} {s['client']} / {s['trigger']}" + \
        (f"  failed: {', '.join(fails)}" if fails else "")


def report(rows, llm, args) -> str:
    ok = [r for r in rows if r["status"] == "ok"]
    cost = sum(r["summary"]["cost_usd"] for r in ok)
    secs = sum(r["summary"]["duration_ms"] for r in ok) / 1000
    out = ["# Evaluation results", "",
           f"Model: `{getattr(llm, 'model', '')}`{' (offline scripted model)' if args.offline else ''} · "
           f"L2 claim check: {'off' if args.no_l2 else 'on'} · runs: {len(rows)} · "
           f"passed all checks: {sum(_passed(r) for r in rows)}/{len(rows)} · total cost ${cost:.2f} · "
           f"total time {secs:.0f}s", "", _prompt_versions(ok), "",
           "| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | "
           "Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        out.append(_table_row(i, r))
    out += ["", "## Failures", ""] + (_failures(rows) or ["None."])
    out += ["", "## Statements the verifier removed or converted", ""] + (_removals(ok) or ["None."])
    out += ["", "## How to read this", "",
            "- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or "
            "relative dates remain in the published text (after one repair and removal).",
            "- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).",
            "- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, "
            "known data issues reported).",
            "- Outputs for each run are in `outputs/<client_id>_<trigger>/`."]
    return "\n".join(out) + "\n"


def _table_row(i, r) -> str:
    s = r["spec"]
    if r["status"] != "ok":
        return f"| {i} | {s['client']} | {s['trigger']} | {r['status']}: {r.get('error', '')} |" + " |" * 10
    c, v, m = r["checks"], r["verifier"], r["summary"]
    mark = {k: "✅" if ok else "❌" for k, (ok, _) in c.items()}
    return (f"| {i} | {s['client']} | {s['trigger']} | {mark['L1/L3 clean']} | {mark['numbers grounded']} | "
            f"{mark['data gaps section']} | {mark['golden']} | {v['first_draft_violations']} | "
            f"{'yes' if v['repaired'] else 'no'} | {v['removed_rules']} | {v['l2_removed']} | {v['l2_questions']} | "
            f"${m['cost_usd']:.3f} | {m['duration_ms'] / 1000:.0f}s |")


def _failures(rows) -> list[str]:
    out = []
    for r in rows:
        s = f"{r['spec']['client']} / {r['spec']['trigger']}"
        if r["status"] != "ok":
            out.append(f"- **{s}**: {r['status']} {r.get('error', '')}")
        out += [f"- **{s}** — {name}: {detail}" for name, (ok, detail) in r["checks"].items() if not ok]
    return out


def _removals(rows) -> list[str]:
    out = []
    for r in rows:
        for d in r["verifier"]["details"]:
            extra = f" → asked instead: _{d['question']}_" if d.get("question") else ""
            out.append(f"- {r['spec']['client']} / {r['spec']['trigger']} ({d['level']}, {d['action']}): "
                       f"\"{d['text']}\" — {'; '.join(d['reasons'])}{extra}")
    return out


def _prompt_versions(rows) -> str:
    if not rows:
        return ""
    ev = json.loads((rows[0]["out_dir"] / "evidence.json").read_text(encoding="utf-8"))
    return "Prompts: " + ", ".join(f"{n} v{p['version']} ({p['sha']})" for n, p in ev["prompts"].items())


if __name__ == "__main__":
    sys.exit(main())
