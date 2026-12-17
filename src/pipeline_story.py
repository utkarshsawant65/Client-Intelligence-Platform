"""Developer portal: a technical walkthrough of one saved run over the system architecture.

Each step names the architecture nodes and edges it lights up (ids match assets/dev_portal.html), the call that runs,
what happens inside, and the run's real values from evidence.json and trace.jsonl. Pure functions over saved files
and the loaded data: no model calls, no new figures.
"""
import re
from collections import Counter

from src.config import AS_OF, EFFORT, MAX_TOKENS, OLLAMA_HOST
from src.planner import load_triggers

PLACEHOLDER = re.compile(r"\{\{F\d+\}\}")


def build_story(run: dict, data) -> dict:
    ev, trace = run["evidence"], run["trace"]
    steps = [_startup(data), _select(ev), _run(ev), _resolve(ev, trace), _quality(ev, trace), _planner(ev, trace),
             _gateway(ev, trace), _tools(ev, trace), _facts(ev), _writer(ev, trace), _rules(ev, trace),
             _l2(ev, trace), _render(ev, run), _back_to_ui(run)]
    total = ev.get("trace_summary", {}).get("duration_ms") or _total_ms(trace)
    return {"client": ev["resolution"].get("client_name", ""), "trigger": ev["plan"].get("label", ""),
            "total_ms": total, "steps": steps}


def _step(id_, title, kind, nodes, edges, call, summary, details, values, example=None, span=None, items=None):
    return {"id": id_, "title": title, "kind": kind, "nodes": nodes, "edges": edges, "call": call,
            "summary": summary, "details": details, "values": values, "example": example, "span": span,
            "items": items or []}


# --- trace helpers ------------------------------------------------------------------------------
def _span(trace, name, step=None):
    for s in trace:
        if s.get("name") == name and (step is None or s.get("step") == step):
            return [s.get("start_ms", 0), s.get("duration_ms", 0)]
    return None


def _llm(trace, name):
    return next((s for s in trace if s.get("step") == "llm" and s.get("name") == name), {})


def _llm_values(call):
    if not call:
        return [["Model call", "not made in this run"]]
    return [["Model", call.get("model", "")], ["Latency", f"{call.get('duration_ms', 0) / 1000:.1f} s"],
            ["Tokens in / out", f"{call.get('input_tokens', 0):,} / {call.get('output_tokens', 0):,}"],
            ["Cost", f"${call.get('cost_usd', 0):.3f}"],
            ["Prompt", f"v{call.get('prompt_version', '?')} · sha {call.get('prompt_sha', '?')}"]]


def _total_ms(trace):
    return max((s.get("start_ms", 0) + s.get("duration_ms", 0) for s in trace if "start_ms" in s), default=0)


def _first_paragraph(markdown: str, heading: str) -> str:
    m = re.search(rf"^##\s+{re.escape(heading)}\s*\n+(.+?)(?:\n\s*\n|\n##|\Z)", markdown, flags=re.M | re.S)
    return m.group(1).strip() if m else ""


# --- steps --------------------------------------------------------------------------------------
def _startup(data):
    tables = [["clients", len(data.clients)], ["contracts", len(data.contracts)], ["contract_lines", len(data.lines)],
              ["usage_monthly", len(data.usage)], ["support_tickets", len(data.tickets)],
              ["crm_opportunities", len(data.opps)], ["meeting_notes", len(data.notes)],
              ["products", len(data.products)]]
    return _step("startup", "App start: SQLite → pandas", "data",
                 ["browser", "app", "db", "sqlite", "data", "config"], ["browser-app", "app-db", "sqlite-db", "db-data"],
                 "streamlit run streamlit_app.py  →  data() = st.cache_resource(db.load)",
                 "Streamlit executes the script top to bottom on every interaction. The data layer loads once per "
                 "process and stays in memory as typed pandas DataFrames.",
                 ["sqlite3.connect('file:…/client_intel.db?mode=ro', uri=True): read-only, the source is never "
                  "modified.", "pd.read_sql('SELECT * FROM <table>') for 8 tables; SQLite stores everything as TEXT.",
                  "prepare(): blank → NA (missing is never zero), casts to Int64 / Float64 / datetime, sorts by key.",
                  "Duplicates dropped by primary key and by business key; each fix logged as a DataIssue.",
                  "Cached twice: functools.lru_cache in db.load and st.cache_resource in the app."],
                 [[f"{t} rows", str(n)] for t, n in tables] +
                 [["DataIssues at load", str(len(data.issues))], ["AS_OF (config.py)", AS_OF.isoformat()]])


def _select(ev):
    req = ev["request"]
    values = [["Client box value", req.get("client", "")], ["Trigger", req.get("trigger", "")],
              ["Rep context", req.get("rep_context") or "(none)"]]
    return _step("select", "Rep selects client + trigger", "ui", ["browser", "app", "uidata", "resolve", "triggers"],
                 ["browser-app", "app-uidata", "uidata-resolve"],
                 "st.selectbox(accept_new_options=True) · ui_data.resolve_typed(text, data.clients)",
                 "Widgets live in the sidebar. A typed name goes through the same resolver the CLI uses; the trigger "
                 "list is read from config/triggers.yaml, so a new trigger appears without code.",
                 ["The browser talks to the Streamlit server over a WebSocket; every widget change re-runs the script.",
                  "Free text is resolved before the widget is drawn; unsure → no pick, candidates shown.",
                  "The UI only displays: all logic lives in src/ui_data.py (unit-tested), never in the layout file."],
                 values)


def _run(ev):
    req = ev["request"]
    return _step("run", "Generate → pipeline.run()", "orchestration", ["app", "pipe", "trace", "cli"],
                 ["app-pipe", "cli-pipe", "pipe-trace"],
                 "run(Request(client, trigger, rep_context), llm_for(choice), data(), use_l2=True, progress=st.write)",
                 "One synchronous orchestrator. The UI and the CLI (python -m src.cli) call the same function with "
                 "the same arguments, so both produce identical outputs.",
                 ["llm_for(choice) builds the model chain: FallbackLLM(AnthropicLLM(), OllamaLLM()) by default.",
                  "Trace(run_id) records every step as a span: start_ms, duration_ms, tokens, cost (thread-safe).",
                  "progress=st.write streams step messages into the UI's status box while it runs."],
                 [["Run id", req.get("request_id") or "(generated)"], ["Model chain", ev.get("model", "")],
                  ["Prompts loaded", ", ".join(f"{n} v{p['version']}" for n, p in ev.get("prompts", {}).items())]])


def _resolve(ev, trace):
    r = ev["resolution"]
    return _step("resolve", "Resolve client", "code", ["pipe", "resolve", "data"], ["pipe-resolve", "data-resolve"],
                 "tools/resolve_client.py · resolve_client(query, data.clients) → Resolution",
                 "Exact ID match first; otherwise every client name is scored with rapidfuzz.",
                 ["Names normalised (case, punctuation, legal suffixes such as plc or GmbH removed).",
                  "score = max(min(token_set_ratio, ratio + 25), WRatio): short names, partial overlaps and typos.",
                  "Accepted only if best ≥ 85 and ≥ 8 points clear of the runner-up; otherwise the run returns "
                  "'ambiguous' / 'not_found' with candidates and stops."],
                 [["Query", r.get("query", "")], ["Resolved to", f"{r.get('client_name', '')} ({r.get('client_id')})"],
                  ["Confidence", f"{r.get('confidence', 0):.2f}"], ["Status", r.get("status", "")]],
                 span=_span(trace, "resolve_client"))


def _quality(ev, trace):
    dq = ev["data_quality"]
    kinds = Counter(i.get("kind", "other") for i in dq.get("issues", []))
    conf = dq.get("data", {}).get("confidence", {})
    return _step("quality", "Data quality", "code", ["pipe", "quality", "data", "config"],
                 ["pipe-quality", "data-quality"],
                 "quality.py · check_data_quality(client_id, data, AS_OF) → ToolResult(issues, confidence)",
                 "Runs before any analysis: per-client checks on the cleaned DataFrames plus the issues found at load.",
                 ["Checks: missing months, short history, usage without contract coverage, status vs dates, ARR vs "
                  "sum of contract lines, stale CRM opportunities, duplicates.",
                  "Each DataIssue has a data-quality dimension and the briefing sections it affects.",
                  "confidence_by_section() maps issues to high / medium / low per section: code, never the model."],
                 [["Issues for this client", str(len(dq.get("issues", [])))]] +
                 [[f"  {k}", str(n)] for k, n in kinds.most_common(4)] +
                 [["Confidence", ", ".join(f"{k} {v}" for k, v in conf.items()) or "n/a"]],
                 span=_span(trace, "data_quality"))


def _planner(ev, trace):
    p, config = ev["plan"], load_triggers()
    cfg = config["triggers"].get(p.get("trigger"), {})
    values = [["always + required (config)", ", ".join(config.get("always", []) + cfg.get("required", []))],
              ["optional (model may add)", ", ".join(cfg.get("optional", [])) or "none"]]
    values += [[f"added: {a['name']}", a.get("reason", "")] for a in p.get("added", [])]
    values += [[f"rejected: {a.get('name')}", a.get("reason", "")] for a in p.get("rejected", [])]
    return _step("planner", "Planner (config + Claude)", "llm",
                 ["pipe", "planner", "triggers", "prompts", "llm", "claude"],
                 ["pipe-planner", "triggers-planner", "prompts-planner", "planner-llm", "llm-claude"],
                 "planner.py · make_plan(trigger, rep_context, llm, trace) → Plan",
                 "Config decides the floor; the model may only add from the trigger's `optional` list, with a reason.",
                 ["User message: JSON with trigger, ask, rep_context, required analyses, optional catalogue.",
                  "Structured output: output_config.format = json_schema (added_analyses[], emphasis[]).",
                  "Validation in code: a name not in `optional` goes to plan.rejected, never into the plan.",
                  "No optional analyses for the trigger → no model call at all."],
                 values + _llm_values(_llm(trace, "planner")), span=_span(trace, "planner", "planner"))


def _gateway(ev, trace):
    calls = [s for s in trace if s.get("step") == "llm"]
    fallbacks = ev.get("model_fallbacks", [])
    return _step("gateway", "Inside a model call: src/llm.py", "llm", ["llm", "claude", "ollama", "config", "env"],
                 ["llm-claude", "llm-ollama", "config-llm", "env-llm"],
                 "client.beta.messages.create(model, max_tokens, system, messages, output_config={effort, format}, "
                 "betas=[server-side-fallback], fallbacks='default')",
                 "Every model step goes through one interface, llm.call(step, system, user, schema). Claude Opus 5.5 "
                 "rejects temperature / top_p / top_k, so depth is set per step with output_config.effort.",
                 ["Effort per step: " + ", ".join(f"{k} {v}" for k, v in EFFORT.items()) + ".",
                  "max_tokens per step: " + ", ".join(f"{k} {v:,}" for k, v in MAX_TOKENS.items()) + ".",
                  "stop_reason checked before reading content: 'refusal' and 'max_tokens' raise LLMError.",
                  "Cost = tokens × list price from config.py; written to the trace span.",
                  f"FallbackLLM: on any Claude error, OllamaLLM ({OLLAMA_HOST}/api/chat) if reachable; every switch "
                  "logged. If the writer still fails, the pipeline publishes a labelled code-only briefing.",
                  "API key from ANTHROPIC_API_KEY (.env, git-ignored)."],
                 [["Model calls in this run", str(len(calls))],
                  ["Steps", ", ".join(c.get("name", "") for c in calls) or "none"],
                  ["Total tokens", f"{sum(c.get('input_tokens', 0) + c.get('output_tokens', 0) for c in calls):,}"],
                  ["Total model cost", f"${sum(c.get('cost_usd', 0) for c in calls):.3f}"],
                  ["Fallbacks used", ", ".join(e["step"] for e in fallbacks) or "none"]])


def _tools(ev, trace):
    spans = {s["name"]: s for s in trace if s.get("step") == "tool"}
    items = [{"name": t["tool"], "facts": len(t.get("facts", [])), "ms": spans.get(t["tool"], {}).get("duration_ms"),
              "none": t.get("none_found", False)} for t in ev.get("tool_results", [])]
    starts = [s["start_ms"] for s in spans.values()]
    span = [min(starts), max(s["start_ms"] + s["duration_ms"] for s in spans.values()) - min(starts)] if starts \
        else None
    return _step("tools", "Analysis tools (parallel)", "code", ["pipe", "tools", "data", "config", "trace"],
                 ["pipe-tools", "data-tools", "pipe-trace"],
                 "ThreadPoolExecutor(max_workers=len(plan.analyses)).map(lambda t: TOOLS[t](cid, data, AS_OF))",
                 "Seven pure functions in src/tools/, one file each. pool.map keeps plan order, so fact IDs are stable "
                 "run to run.",
                 ["Signature: tool(client_id, data, as_of) → ToolResult(facts, issues, source_ids, data, none_found).",
                  "Pandas only: YoY usage over the last 3 complete months, utilisation per product-month, notice "
                  "deadline = end_date − notice_period_days, CSAT ignoring blanks…",
                  "Empty input returns an explicit 'none found', never an exception.",
                  "Every fact carries the source row IDs it was computed from."],
                 [["Tools", str(len(items))], ["Facts", str(sum(i["facts"] for i in items))],
                  ["Wall-clock", f"{span[1]} ms" if span else "n/a"]], span=span, items=items)


def _facts(ev):
    facts = ev.get("facts", [])
    f = next((x for x in facts if x.get("tool_call_id", "").startswith("contract_status")), facts[0] if facts else None)
    example = None
    if f:
        example = {"label": "FactStore.table() row the writer sees", "lines": [
            f'{{"id": "{f["fact_id"]}", "label": "{f["label"]}", "display": "{f["display"]}", '
            f'"tool": "{f["tool_call_id"]}"}}', f"source rows: {', '.join(f['source_ids'][:3])}"]}
    return _step("facts", "Fact store", "code", ["tools", "facts"], ["tools-facts"],
                 "fact_store.py · FactStore.add(ToolResult) → F1…Fn",
                 "Flattens all tool outputs into one ID space. The writer gets IDs, labels and display text: no raw "
                 "values to copy or miscalculate.",
                 ["IDs assigned in plan order: F<n> = position in the store.",
                  "Citation rule: ≤ 2 source rows → cite them directly; more → cite the tool call [calc:tool#n].",
                  "known_citations() is the allow-list the verifier checks every citation against."],
                 [["Facts", str(len(facts))], ["Distinct source rows cited", str(len(ev.get("source_rows", {})))]],
                 example=example)


def _writer(ev, trace):
    draft = (ev["verifier"].get("drafts") or [""])[0]
    line = _first_paragraph(draft, "Headline")
    values = [["Placeholders in first draft", str(len(PLACEHOLDER.findall(draft)))]]
    if ev["verifier"].get("writer_mode") != "llm":
        values.insert(0, ["Writer", "failed → code-only fallback_draft()"])
    return _step("writer", "Writer (Claude)", "llm", ["pipe", "writer", "facts", "prompts", "llm", "claude"],
                 ["facts-writer", "pipe-writer", "prompts-writer", "writer-llm", "llm-claude"],
                 "writer.py · write(llm, build_payload(profile, plan, rep_context, store, notes, issues, "
                 "confidence, tool_notes), trace)",
                 "Free-text Markdown (no JSON schema). The model may only reference figures as {{F<n>}} and must cite "
                 "every sentence; numbers are typed by code later.",
                 ["Payload: client profile, plan sections + emphasis, fact table, attributed notes, data issues.",
                  "prompts/writer.md is versioned (YAML front matter); version + sha256 go into the trace.",
                  "effort 'medium', max_tokens 16,000."],
                 values + _llm_values(_llm(trace, "writer")), span=_span(trace, "writer", "llm"),
                 example={"label": "First draft, as returned by the API", "lines": [line]} if line else None)


def _rules(ev, trace):
    v = ev["verifier"]
    first, after = v.get("rule_violations_first_draft") or [], v.get("rule_violations_after_repair") or []
    repair = _llm(trace, "writer_repair")
    span = _span(trace, "L1+L3 first draft")
    if repair and span:
        span = [span[0], repair["start_ms"] + repair["duration_ms"] - span[0]]
    values = [["First-draft violations", str(len(first))], ["Repair call", "yes" if repair else "no"],
              ["Still failing → removed", str(len(after))]]
    values += [[f"  {n}×", r] for r, n in Counter(x.get("reason", "") for x in first).most_common(3)]
    return _step("rules", "L1 + L3 rule checks, one repair", "code",
                 ["writer", "verifier", "facts", "llm", "claude"],
                 ["writer-verifier", "facts-verifier", "verifier-writer", "writer-llm", "llm-claude"],
                 "verifier.py · rule_violations(Document(draft), store, known_citations) → [violation]",
                 "Pure regex/code checks on each sentence (Document splits sections → claims). Failures get exactly "
                 "one repair call with the problem list; what still fails is removed by remove_violations().",
                 ["L1: no digit outside {{F}} / [citation] (P1–P4 allowed); every sentence cited; inside a planned "
                  "section; every F-id and citation exists.",
                  "L3: meeting-note content attributed to a person; no forecast stated as fact ('will churn'); no "
                  "undated past events ('last week').",
                  "Final check after L2: rule_violations must be empty on what is published."],
                 values + (_llm_values(repair) if repair else []), span=span)


def _l2(ev, trace):
    v, call = ev["verifier"], _llm(trace, "verifier_l2")
    l2 = v.get("l2", [])
    example = None
    if l2:
        x = l2[0]
        example = {"label": f"Verdict → {x.get('action', '').replace('_', ' ')}",
                   "lines": [x.get("text", ""), "reason: " + "; ".join(x.get("reasons", []))]}
    return _step("l2", "L2 claim check (Claude)", "llm", ["verifier", "facts", "data", "llm", "claude"],
                 ["facts-verifier", "data-verifier", "verifier-llm", "llm-claude"],
                 "verifier.py · l2_check(doc, store, data, llm, trace, make_evidence_lookup(...))",
                 "Second model call, structured output: for each claim, the substituted text plus the evidence it "
                 "cites (fact values + source-row text) → verdict supported / unsupported / contradicted.",
                 ["unsupported → removed; contradicted → removed and turned into a question for the rep (digits "
                  "stripped from questions).",
                  "If the call fails, the rule-checked draft is kept and the briefing says L2 did not run.",
                  "effort 'low': a yes/no judgement per claim does not need deep reasoning."],
                 [["Ran", "yes" if v.get("l2_ran") else "no"], ["Claims sent", str(call.get("claims", "n/a"))],
                  ["Removed", str(sum(1 for x in l2 if x.get("action") == "removed"))],
                  ["→ questions", str(sum(1 for x in l2 if x.get("action") == "converted_to_question"))]] +
                 _llm_values(call), span=_span(trace, "L2 claim check"), example=example)


def _render(ev, run):
    draft = (ev["verifier"].get("drafts") or [""])[-1]
    before, after = _first_paragraph(draft, "Headline"), _first_paragraph(run["briefing"], "Headline")
    return _step("render", "Render + persist", "code", ["verifier", "render", "facts", "pipe", "out", "trace"],
                 ["verifier-render", "facts-render", "render-out", "trace-out"],
                 "render.py · header() + substitute(body, store) + data_gaps(...)  →  outputs/<cid>_<trigger>/",
                 "Code replaces every {{F<n>}} with the fact's display value, de-duplicates repeated citations, and "
                 "appends the code-generated 'Data gaps and confidence' section.",
                 ["_require_usable(): if < 50% of planned sections survived verification → code-only briefing.",
                  "evidence.json = request, prompts (version + sha), plan, quality, tool results, facts, cited source "
                  "rows, verifier decisions, fallbacks.", "trace.jsonl = one JSON line per span."],
                 [["Removed + listed in briefing", str(len(ev["verifier"].get("removed", [])) +
                                                       len(ev["verifier"].get("l2", [])))]],
                 example={"label": "substitute()", "before": before, "after": after} if before and after else None)


def _back_to_ui(run):
    files = [[f.name, f"{f.stat().st_size / 1024:.0f} KB"] for f in sorted(run["path"].iterdir()) if f.is_file()]
    s = run["evidence"].get("trace_summary", {})
    return _step("ui", "Back in the UI", "ui", ["out", "uidata", "app", "browser", "evals"],
                 ["out-uidata", "app-uidata", "browser-app", "out-evals"],
                 "st.rerun() → ui_data.list_runs() / load_run(path) → tabs · briefing_pdf() on download",
                 "The UI never recomputes a business figure: it reads the saved files. Saved runs open for free; the "
                 "PDF is rendered from the verified Markdown on demand.",
                 ["ui_data.problems() shows a warning only if a check failed (fallback, ungrounded number, L2 off).",
                  "Offline only (dimmed): evals/ re-check number grounding and score quality with a judge; they never "
                  "change what is published."],
                 files + [["Run total", f"{s.get('duration_ms', 0) / 1000:.1f} s · ${s.get('cost_usd', 0):.3f} · "
                                        f"{s.get('llm_calls', 0)} model / {s.get('tool_calls', 0)} tool calls"]])
