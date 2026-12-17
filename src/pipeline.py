"""Orchestration: resolve -> data quality -> plan -> tools (parallel) -> fact store -> writer -> verifier -> render.

Writes outputs/<client_id>_<trigger>/briefing.md, evidence.json and trace.jsonl.
"""
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

from src import db
from src.config import AS_OF, OUTPUTS_DIR
from src.fact_store import FactStore
from src.planner import make_plan
from src.prompts import load_prompt
from src.quality import check_data_quality
from src.render import data_gaps, header, substitute
from src.sources import source_text
from src.tools.client_profile import get_client_profile
from src.tools.contract_status import get_contract_status
from src.tools.meeting_notes import get_meeting_notes
from src.tools.opportunities import get_opportunities
from src.tools.resolve_client import resolve_client
from src.tools.support_summary import get_support_summary
from src.tools.usage_trend import get_usage_trend
from src.tools.whitespace import get_whitespace
from src.trace import Trace
from src.verifier import (CITATION, Document, l2_check, make_evidence_lookup, remove_violations,
                          rule_violations)
from src.writer import build_payload, fallback_draft, write

TOOLS = {"client_profile": get_client_profile, "contract_status": get_contract_status,
         "usage_trend": get_usage_trend, "support_summary": get_support_summary, "whitespace": get_whitespace,
         "meeting_notes": get_meeting_notes, "opportunities": get_opportunities}
SECTION_OF = {"client_profile": "profile", "contract_status": "contract", "usage_trend": "usage",
              "support_summary": "support", "whitespace": "whitespace", "opportunities": "opportunities",
              "meeting_notes": "relationship"}


@dataclass
class Request:
    client: str
    trigger: str
    rep_context: str = ""
    request_id: str = ""


@dataclass
class RunResult:
    status: str                       # ok | ambiguous | not_found
    request: Request
    resolution: dict = field(default_factory=dict)
    out_dir: Path | None = None
    summary: dict = field(default_factory=dict)


def run(req: Request, llm, data: db.Data | None = None, out_root: Path = OUTPUTS_DIR, use_l2: bool = True,
        progress: Callable[[str], None] | None = None) -> RunResult:
    step = progress or (lambda _msg: None)            # optional live progress for the UI
    data = data or db.load()
    getattr(llm, "reset", lambda: None)()              # model-fallback log is per run
    trace = Trace(req.request_id or uuid.uuid4().hex[:8])
    step("Resolving client")
    with trace.span("resolve_client", query=req.client):
        res = resolve_client(req.client, data.clients)
    if res.status != "resolved":
        return RunResult(status=res.status, request=req, resolution=res.model_dump())
    cid = res.client_id
    step(f"Checking data quality for {res.client_name}")
    with trace.span("data_quality"):
        quality = check_data_quality(cid, data, AS_OF)
    step("Planning analyses for the trigger")
    with trace.span("planner"):
        plan = make_plan(req.trigger, req.rep_context, llm, trace)
    step(f"Running {len(plan.analyses)} tools in parallel: {', '.join(plan.analyses)}")
    results = _run_tools(plan.analyses, cid, data, trace)
    store = FactStore()
    for r in results:
        store.add(r)
    step(f"Writing the briefing from {len(store.facts)} facts, then verifying it (L1, L3, L2)")
    briefing, verifier = _write_and_verify(req, plan, cid, data, store, results, quality, llm, trace, use_l2)
    step("Saving briefing, evidence and trace")
    out_dir = out_root / f"{cid}_{req.trigger}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "briefing.md").write_text(briefing, encoding="utf-8")
    evidence = _evidence(req, res, plan, quality, results, store, data, verifier, briefing, llm, trace)
    (out_dir / "evidence.json").write_text(json.dumps(evidence, indent=2, default=str, ensure_ascii=False),
                                           encoding="utf-8")
    trace.write(out_dir / "trace.jsonl")
    return RunResult(status="ok", request=req, resolution=res.model_dump(), out_dir=out_dir,
                     summary={**trace.totals(), "removed": len(verifier["removed"]) + len(verifier["l2"])})


def _run_tools(analyses, cid, data, trace):
    def call(name):
        with trace.span("tool", name):
            return TOOLS[name](cid, data, AS_OF)
    with ThreadPoolExecutor(max_workers=len(analyses)) as pool:
        return list(pool.map(call, analyses))            # map keeps plan order -> stable fact IDs


def _write_and_verify(req, plan, cid, data, store, results, quality, llm, trace, use_l2):
    by_tool = {r.tool: r for r in results}
    profile = {"client_id": cid, **{f.key: f.value for f in by_tool["client_profile"].facts}}
    notes = by_tool["meeting_notes"].data.get("notes", []) if "meeting_notes" in by_tool else []
    tool_notes = [r.note for r in results if r.note]
    confidence = quality.data["confidence"]
    payload = build_payload(profile, plan, req.rep_context, store, notes, quality.issues, confidence, tool_notes)
    known = store.known_citations() | {f"client:{cid}"} | {f"product:{p}" for p in data.products["product_id"]}
    try:
        body, report = _llm_briefing(payload, store, data, known, llm, trace, use_l2)
        _require_usable(body, plan)                     # a mostly-empty verified draft is worse than code-only
    except Exception as exc:                              # model unavailable: code-only briefing, clearly labelled
        with trace.span("writer", "fallback", error=f"{type(exc).__name__}: {exc}"):
            body = fallback_draft(payload, store)
        report = {"writer_mode": "fallback", "writer_error": f"{type(exc).__name__}: {exc}", "removed": [],
                  "l2": [], "l2_ran": False, "rule_violations_first_draft": [], "rule_violations_after_repair": None,
                  "final_rule_violations": [], "drafts": []}
    events = getattr(llm, "events", [])
    if events:
        steps = ", ".join(dict.fromkeys(e["step"] for e in events))
        tool_notes = tool_notes + [f"Claude was unavailable for: {steps}. Those steps were produced by the local "
                                   f"fallback model ({events[0]['served_by']}); the same rule checks applied."]
    if report.get("l2_error"):
        tool_notes = tool_notes + ["The model claim check (L2) could not run for this briefing (the model service "
                                   "was unreachable); the code rule checks (L1, L3) still passed on every sentence."]
    sections_used = {SECTION_OF[a] for a in plan.analyses}
    gaps = data_gaps(quality.issues, confidence, sections_used, tool_notes, report["removed"] + report["l2"])
    briefing = header(profile, plan, req.rep_context) + "\n\n" + substitute(body, store) + "\n" + gaps + "\n"
    return briefing, report


MIN_FILLED_SECTIONS = 0.5


def _require_usable(body: str, plan) -> None:
    sections = [s for s in plan.sections if s != "Questions for the rep"]
    filled = {c.section for c in Document(body).claims()}
    if sum(s in filled for s in sections) < MIN_FILLED_SECTIONS * len(sections):
        raise ValueError(f"model output unusable after verification: only {sum(s in filled for s in sections)} of "
                         f"{len(sections)} planned sections kept any verified content")


def _llm_briefing(payload, store, data, known, llm, trace, use_l2):
    draft = write(llm, payload, trace)
    doc = Document(draft)
    with trace.span("verifier", "L1+L3 first draft"):
        first = rule_violations(doc, store, known)
    drafts, after = [draft], first
    if first:
        repaired = write(llm, payload, trace, violations=first, previous=draft)
        drafts.append(repaired)
        doc = Document(repaired)
        with trace.span("verifier", "L1+L3 after repair"):
            after = rule_violations(doc, store, known)
    removed = remove_violations(doc, after)
    l2, l2_error = [], ""
    if use_l2:
        lookup = make_evidence_lookup(store, data, source_text)
        try:                                              # L2 failing must not throw away a rule-checked draft
            with trace.span("verifier", "L2 claim check"):
                l2 = l2_check(doc, store, data, llm, trace, lookup)
        except Exception as exc:
            l2_error = f"{type(exc).__name__}: {exc}"
    final = rule_violations(doc, store, known)           # must be empty: L1/L3 hold on what we publish
    return doc.markdown(), {"writer_mode": "llm", "rule_violations_first_draft": first,
                            "rule_violations_after_repair": after if len(drafts) > 1 else None, "removed": removed,
                            "l2": l2, "l2_ran": use_l2 and not l2_error, "l2_error": l2_error,
                            "final_rule_violations": final, "drafts": drafts}


def _evidence(req, res, plan, quality, results, store, data, verifier, briefing, llm, trace):
    cited = sorted(set(CITATION.findall(briefing)))
    return {
        "request": asdict(req), "as_of": AS_OF.isoformat(), "model": getattr(llm, "model", ""),
        "prompts": {n: {"version": load_prompt(n).version, "sha": load_prompt(n).sha}
                    for n in ("planner", "writer", "verifier_l2")},
        "resolution": res.model_dump(), "plan": plan.model_dump(),
        "data_quality": quality.model_dump(),
        "tool_results": [r.model_dump() for r in results],
        "facts": [f.model_dump() for f in store.facts.values()],
        "source_rows": {c: source_text(data, c) for c in cited if not c.startswith("calc:")},
        "verifier": verifier,
        "model_fallbacks": list(getattr(llm, "events", [])),
        "trace_summary": trace.totals(),
    }
