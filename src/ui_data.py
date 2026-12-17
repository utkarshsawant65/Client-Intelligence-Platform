"""Data layer for the Streamlit UI. Pure functions over saved runs and the data, so the UI logic is testable.

The UI never computes a business figure itself: everything shown comes from evidence.json (tool facts) or the
same tools/quality checks the pipeline uses.
"""
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd

from evals.grounding import ungrounded_numbers
from src.config import AS_OF, OUTPUTS_DIR
from src.db import Data
from src.months import last_complete_month, month_range
from src.tools.resolve_client import resolve_client
from src.verifier import CITATION

RUN_DIR = re.compile(r"^(C\d+)_([a-z_]+)$")


# --- client box: a typed name goes through the same resolver as the CLI ------------------------
def resolve_typed(text: str, clients: pd.DataFrame) -> tuple[str | None, str]:
    """(client_id or None, note for the rep). Unsure → no pick and the closest candidates, never a guess."""
    r = resolve_client(text, clients)
    if r.status == "resolved":
        return r.client_id, f"“{text}” → {r.client_name} · match {r.confidence:.0%}"
    closest = ", ".join(f"{c.client_name} ({c.score:.0f}%)" for c in r.candidates)
    why = "ambiguous" if r.status == "ambiguous" else "no match"
    return None, f"⚠ “{text}”: {why}, so nothing was picked." + (f" Closest: {closest}." if closest else "")


# --- saved runs ---------------------------------------------------------------------------
def list_runs(out_root: Path = OUTPUTS_DIR) -> dict[tuple[str, str], Path]:
    if not out_root.exists():
        return {}
    runs = {}
    for d in sorted(out_root.iterdir()):
        m = RUN_DIR.match(d.name)
        if m and (d / "briefing.md").exists() and (d / "evidence.json").exists():
            runs[(m.group(1), m.group(2))] = d
    return runs


def load_run(path: Path) -> dict:
    trace_file = path / "trace.jsonl"
    trace = [json.loads(l) for l in trace_file.read_text(encoding="utf-8").splitlines()] if trace_file.exists() else []
    quality_file = path / "quality.json"
    quality = json.loads(quality_file.read_text(encoding="utf-8")) if quality_file.exists() else None
    return {"path": path, "briefing": (path / "briefing.md").read_text(encoding="utf-8"),
            "evidence": json.loads((path / "evidence.json").read_text(encoding="utf-8")), "trace": trace,
            "quality": quality}


# --- facts and headline figures ----------------------------------------------------------------
def fact_index(evidence: dict) -> dict[str, dict]:
    return {f"{f['tool_call_id'].split('#')[0]}.{f['key']}": f for f in evidence["facts"]}


def kpis(evidence: dict) -> list[dict]:
    f = fact_index(evidence)
    get = lambda key: f[key]["display"] if key in f else None
    in_force = f.get("contract_status.contract_in_force", {}).get("value")
    out = [{"label": "Current ARR" if in_force else "Last contract ARR",
            "value": get("contract_status.arr_eur") or get("contract_status.last_contract_arr_eur") or "—",
            "note": "contract in force" if in_force else "no contract in force"},
           {"label": "Notice deadline", "value": get("contract_status.days_to_notice_deadline") or "—",
            "note": get("contract_status.notice_deadline") or "no contract in force"},
           {"label": "CRM renewal vs ARR", "value": get("contract_status.crm_renewal_vs_arr_pct") or "—",
            "note": get("contract_status.crm_renewal_stage") or "no open renewal in CRM"},
           {"label": "Avg CSAT (window)", "value": get("support_summary.avg_csat") or "—",
            "note": get("support_summary.csat_answered") or "support not analysed"},
           {"label": "Open tickets", "value": get("support_summary.open_tickets") or "—",
            "note": get("support_summary.oldest_open_ticket_age_days") and
            f"oldest {get('support_summary.oldest_open_ticket_age_days')}" or ""}]
    conf = evidence["data_quality"]["data"].get("confidence", {})
    worst = min(conf.values(), key=["low", "medium", "high"].index) if conf else "—"
    out.append({"label": "Lowest data confidence", "value": worst,
                "note": ", ".join(k for k, v in conf.items() if v == worst) if conf else ""})
    return out


# --- commercial view (contract, white-space, support, notes) ------------------------------------
def _tool_result(evidence: dict, tool: str) -> dict | None:
    return next((t for t in evidence.get("tool_results", []) if t["tool"] == tool), None)


def tool_facts(evidence: dict, tool: str) -> list[dict]:
    return [{"fact": f["label"], "value": f["display"], "sources": ", ".join(f["source_ids"][:3])}
            for f in evidence.get("facts", []) if f["tool_call_id"].split("#")[0] == tool]


def meeting_notes(evidence: dict) -> list[dict]:
    r = _tool_result(evidence, "meeting_notes")
    return r["data"].get("notes", []) if r else []


def clean_note_body(body: str) -> str:
    """The card already shows title, date and author: drop those repeated header lines and empty lines."""
    keep = [l.strip() for l in body.splitlines()
            if l.strip() and not l.lstrip().startswith("#") and not re.match(r"^(Date|Author):", l.strip())]
    return "\n".join(keep)


def whitespace_rows(evidence: dict) -> list[dict]:
    r = _tool_result(evidence, "whitespace")
    if not r:
        return []
    facts = {f["key"]: f["display"] for f in r["facts"]}
    return [{"product": p, "fit": fit["tier"], "score": fit["points"], "why": "; ".join(fit["signals"]),
             "peers": facts.get(f"{p}.peer_adoption", ""), "list price from": facts.get(f"{p}.list_price_from_eur", ""),
             "watch out": facts.get(f"{p}.recently_lost", "")}
            for p, fit in ((p, r["data"].get("fit", {}).get(p, {"tier": "—", "points": None, "signals": []}))
                           for p in r["data"].get("candidates", []))]


def volume_upsell_rows(evidence: dict) -> list[dict]:
    r = _tool_result(evidence, "whitespace")
    if not r:
        return []
    facts = {f["key"]: f["display"] for f in r["facts"]}
    return [{"product": p, "signal": facts.get(f"{p}.volume_upsell", "")} for p in r["data"].get("volume_upsell", [])]


# --- citations ---------------------------------------------------------------------------------
def citations(briefing: str) -> list[str]:
    return sorted(set(CITATION.findall(briefing)), key=lambda c: (c.startswith("calc:"), c))


def explain_citation(cite: str, evidence: dict) -> dict:
    if cite.startswith("calc:"):
        call = cite.split(":", 1)[1]
        items = [{"fact": f["fact_id"], "what": f["label"], "value": f["display"],
                  "built from": ", ".join(f["source_ids"][:6]) + (" …" if len(f["source_ids"]) > 6 else "")}
                 for f in evidence["facts"] if f["tool_call_id"] == call]
        return {"kind": "computed", "items": items}
    row = evidence.get("source_rows", {}).get(cite)
    items = [dict(kv.split("=", 1) for kv in row.split("; ") if "=" in kv)] if row else []
    return {"kind": "source row", "items": items}


# --- usage (from the data, same rules as the tools) ----------------------------------------------
def usage_frame(data: Data, client_id: str, as_of: date = AS_OF) -> pd.DataFrame:
    u = data.usage[data.usage["client_id"] == client_id]
    if u.empty:
        return pd.DataFrame(columns=["product_id", "month", "units_used", "included_units", "status", "usage_id"])
    last = last_complete_month(as_of)
    frames = []
    for product, s in u.groupby("product_id", sort=True):
        grid = pd.DataFrame({"month": month_range(s["month"].min(), last)})
        f = grid.merge(s[["month", "units_used", "included_units", "usage_id"]], on="month", how="left")
        f["product_id"] = product
        frames.append(f)
    out = pd.concat(frames, ignore_index=True)
    out["status"] = out.apply(_status, axis=1)
    return out[["product_id", "month", "units_used", "included_units", "status", "usage_id"]]


def _status(r) -> str:
    if pd.isna(r["usage_id"]):
        return "missing"
    if r["units_used"] == 0:
        return "zero"
    if pd.notna(r["included_units"]) and r["units_used"] > r["included_units"]:
        return "over included"
    return "reported"


# --- verifier audit, trace, data quality ----------------------------------------------------------
def audit(run: dict) -> dict:
    v = run["evidence"]["verifier"]
    return {"writer_mode": v.get("writer_mode", "llm"),
            "first_draft_violations": len(v.get("rule_violations_first_draft") or []),
            "repaired": len(v.get("drafts", [])) > 1,
            "removed": v.get("removed", []), "l2": v.get("l2", []), "l2_ran": v.get("l2_ran", False),
            "final_violations": len(v.get("final_rule_violations") or []),
            "ungrounded": ungrounded_numbers(run["briefing"], run["evidence"]),
            "first_draft_detail": v.get("rule_violations_first_draft") or [],
            "prompts": run["evidence"].get("prompts", {})}


def problems(run: dict, a: dict) -> list[str]:
    """Only what went wrong in this run; an empty list means every check passed and the UI shows nothing."""
    out = []
    if a["writer_mode"] != "llm":
        out.append("The model writer failed, so this is the code-only briefing (figures only, no narrative).")
    if a["ungrounded"]:
        out.append(f"Numbers not found in the evidence: {', '.join(a['ungrounded'])}.")
    if a["final_violations"]:
        out.append(f"{a['final_violations']} statement(s) still break a reporting rule.")
    if a["writer_mode"] == "llm" and not a["l2_ran"]:
        out.append("The L2 claim check did not run: statements were rule-checked only.")
    if fallbacks := run["evidence"].get("model_fallbacks"):
        out.append("The local model took over for: " + ", ".join(e["step"] for e in fallbacks) + ".")
    return out


def trace_frame(trace: list[dict]) -> pd.DataFrame:
    spans = [s for s in trace if s.get("step") != "summary"]
    if not spans:
        return pd.DataFrame(columns=["name", "kind", "start_ms", "end_ms", "duration_ms", "tokens", "cost_usd"])
    t = pd.DataFrame(spans)
    t["kind"] = t["step"].map({"tool": "tool", "llm": "model call", "verifier": "verifier"}).fillna("pipeline")
    t["end_ms"] = t["start_ms"] + t["duration_ms"]
    t["tokens"] = t.get("input_tokens", 0).fillna(0) + t.get("output_tokens", 0).fillna(0) \
        if "input_tokens" in t else 0
    t["cost_usd"] = t["cost_usd"].fillna(0) if "cost_usd" in t else 0.0
    return t[["name", "kind", "start_ms", "end_ms", "duration_ms", "tokens", "cost_usd"]]


def quality_frame(evidence: dict) -> pd.DataFrame:
    issues = evidence["data_quality"]["issues"]
    if not issues:
        return pd.DataFrame(columns=["dimension", "issue", "severity", "message", "sources"])
    return pd.DataFrame([{"dimension": i.get("dimension", ""), "issue": i["kind"].replace("_", " "),
                          "severity": i["severity"], "message": i["message"],
                          "sources": ", ".join(i["source_ids"][:5])} for i in issues])
