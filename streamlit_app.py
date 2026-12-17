"""Client Intelligence Agent — UI.

    streamlit run streamlit_app.py

Shows *why* each statement can be trusted: every figure links to its source rows, every verifier decision is
visible, data gaps are shown, and the run trace shows cost and timing. Saved runs open for free; generating a new
briefing calls the model (needs ANTHROPIC_API_KEY). All logic lives in src/ui_data.py (tested); this file is layout.
"""
import html
import json
import os

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src import db, ui_data as ui
from src.briefing_pdf import briefing_pdf
from src.pipeline_story import build_story
from src.cli import _load_dotenv
from src.config import AS_OF, MODEL, OUTPUTS_DIR, ROOT
from src.pipeline import Request, run
from src.planner import load_triggers
from src.portfolio import ORDER, build_portfolio
from src.verifier import CITATION

st.set_page_config(page_title="Client Intelligence Workbench", page_icon="◆", layout="wide")
_load_dotenv(ROOT / ".env")

ACCOUNT, PORTFOLIO = "Account Intelligence", "Portfolio Radar"
POSTURE_COLOURS = {"At risk": "#dc2626", "Renewal window": "#d97706", "Expansion signal": "#0d9488", "Steady": "#64748b"}
POSTURE_TAG = {"At risk": "risk", "Renewal window": "renewal", "Expansion signal": "growth", "Steady": "steady"}
STATUS_COLOURS = {"reported": "#4f46e5", "over included": "#dc2626", "zero": "#d97706", "missing": "#94a3b8"}
CONF_ICON = {"high": "🟢", "medium": "🟠", "low": "🔴"}

st.markdown(f"<style>{(ROOT / 'assets' / 'workbench.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)


# --- cached data --------------------------------------------------------------------------------
@st.cache_resource
def data():
    return db.load()


@st.cache_data
def portfolio_rows():
    return build_portfolio(data())


def chip(text, kind=""):
    return f'<span class="chip {kind}">{text}</span>'


def section(title, explain=None):
    """Section title; an explanation, if any, sits in a hover ⓘ instead of a caption line."""
    st.markdown(f'<div class="sec">{title}{tip(title, explain, opens="right") if explain else ""}</div>',
                unsafe_allow_html=True)


# --- sidebar ------------------------------------------------------------------------------------
def sidebar():
    st.sidebar.markdown(
        f"""<div class="brand"><div class="brand-title"><span>◆</span> ASTER VALE{tip(
            f"Data as of {AS_OF.day} {AS_OF:%b %Y}", "The data was extracted on this date; the agent treats it as "
            "today for every deadline, trend and age.")}</div>
        <div class="brand-sub">Client Intelligence Workbench</div></div>""", unsafe_allow_html=True)
    view = st.sidebar.radio("Workspace", [ACCOUNT, PORTFOLIO], key="view", label_visibility="collapsed")
    cid = client_box()
    triggers = load_triggers()["triggers"]
    trigger = st.sidebar.radio("Trigger", list(triggers), format_func=lambda t: triggers[t]["label"], key="trigger",
                               help="\n\n".join(f"**{t['label']}**: “{t['ask']}”" for t in triggers.values()))
    context = st.sidebar.text_area("Rep's context (optional)", placeholder="What the rep wants to know…", height=80)
    return view, cid, trigger, context


def tip(title, body, opens="left"):
    """Hover ⓘ for custom HTML (same reading order as Streamlit's help: bold title, then the explanation)."""
    return (f'<span class="tip {opens}">ⓘ<span class="tip-body"><b>{html.escape(title)}</b><br>{html.escape(body)}'
            f'</span></span>')


def client_box():
    """One box, empty until the rep picks or types. The list shows names only (the ID is still accepted as
    input, not shown); a typed name or ID is resolved on Enter, with its match confidence."""
    clients = data().clients.sort_values("client_name")
    labels = {r.client_id: f"{r.client_name} ({r.segment})" for r in clients.itertuples()}
    last = st.session_state.setdefault("last_cid", None)
    value = st.session_state.get("cid")
    if value is not None and value not in labels:            # free text typed last run: resolve before drawing
        resolved, st.session_state["client_note"] = ui.resolve_typed(value, data().clients)
        st.session_state["cid"] = resolved or last           # unsure → keep the previous client, never guess
    elif value is not None and value != last:                # picked from the list
        st.session_state["client_note"] = None
    cid = st.sidebar.selectbox("Client", list(labels), format_func=lambda v: labels.get(v, v), key="cid",
                               index=None, placeholder="Select or type a client…", accept_new_options=True,
                               help="Pick from the list, or type a name or ID the way a rep would and press "
                                    "Enter. The agent matches it and shows its confidence, or lists candidates "
                                    "instead of guessing.")
    if note := st.session_state.get("client_note"):
        st.sidebar.caption(note)
    st.session_state["last_cid"] = cid
    return cid


def run_controls(cid, trigger, context, saved):
    st.sidebar.divider()
    from src.llm import model_options
    options = model_options(bool(os.environ.get("ANTHROPIC_API_KEY")), local_models())
    current = st.session_state.get("model_choice")
    current = current if current in options else (options[0] if options else None)
    st.sidebar.selectbox("Model", options or ["No model available"], key="model_choice", disabled=not options,
                         help=f"**{current}**\n\n{model_caption(current)}" if options else None)
    if not options:
        st.sidebar.caption("Set ANTHROPIC_API_KEY in .env, or start Ollama, to generate. Saved briefings still open.")
    with st.sidebar.expander("Advanced"):
        l2 = st.checkbox("L2 claim check (model as verifier)", value=True,
                         help="**L2 claim check**\n\nA model reads each statement next to its cited evidence: "
                              "unsupported statements are removed, contradicted ones become questions for the rep.")
    if saved:
        st.sidebar.caption("✓ Showing the saved briefing (opened free).")
    if st.sidebar.button("Regenerate briefing" if saved else "Generate briefing", type="primary",
                         disabled=not options or cid is None, width="stretch"):
        generate(cid, trigger, context, l2, current)
    portal = st.session_state.get("dev_portal", False)
    st.sidebar.button("Close developer portal" if portal else "Developer portal", icon=":material/account_tree:",
                      width="stretch", on_click=_toggle_portal, help="**Developer portal**\n\nAn animated replay of "
                      "how the backend built this briefing, step by step, with the run's real values.")


def _toggle_portal():
    st.session_state["dev_portal"] = not st.session_state.get("dev_portal", False)


@st.cache_data(ttl=30)
def local_models() -> list[str]:
    from src.llm import ollama_models
    return ollama_models()


def model_caption(choice: str) -> str:
    from src.config import OLLAMA_MODEL
    from src.llm import CLAUDE_ONLY, CLAUDE_WITH_FALLBACK
    if choice == CLAUDE_WITH_FALLBACK:
        ready = OLLAMA_MODEL in local_models()
        return (f"About $0.35 and one minute per briefing. If Claude fails, {OLLAMA_MODEL} takes over "
                f"({'ready' if ready else 'not running, so the code-only briefing is the fallback'}).")
    if choice == CLAUDE_ONLY:
        return "About $0.35 and one minute per briefing. No local fallback; if Claude fails, the code-only briefing is used."
    return ("Free and private, but slower (minutes on a CPU). Small local models usually fail the writing checks, "
            "in which case the verified code-only briefing is published.")


def generate(cid, trigger, context, l2, choice):
    from src.llm import llm_for
    with st.status(f"Generating briefing with {choice}…", expanded=True) as status:
        result = run(Request(client=cid, trigger=trigger, rep_context=context), llm_for(choice), data(),
                     use_l2=l2, progress=st.write)
        if result.status != "ok":
            status.update(label=f"Stopped: client {result.status}", state="error")
            return
        s = result.summary
        status.update(label=f"Done in {s['duration_ms'] / 1000:.0f}s · ${s['cost_usd']:.3f} · "
                            f"{s['removed']} statement(s) removed or turned into questions", state="complete")
    st.rerun()


# --- account view -------------------------------------------------------------------------------
def account_view(cid, trigger, context):
    if cid is None:
        run_controls(None, trigger, context, None)
        st.info("Select or type a client in the sidebar to open its briefing.")
        return
    saved = ui.list_runs(OUTPUTS_DIR).get((cid, trigger))
    run_controls(cid, trigger, context, saved)
    r = ui.load_run(saved) if saved else None
    if st.session_state.get("dev_portal"):
        dev_portal_view(r)
        return
    header(cid, trigger, r)
    if r is None:
        st.info("No briefing yet for this client and trigger. Use **Generate briefing** in the sidebar.")
        return
    a = ui.audit(r)
    for problem in ui.problems(r, a):          # shown only when something went wrong
        st.warning(problem, icon="⚠️")
    kpi_row(r["evidence"])
    briefing, checks, more = st.tabs(["Briefing", "How it was checked", "More detail"])
    with briefing:
        briefing_tab(r)
    with checks:
        checks_tab(r, a)
    with more:
        more_tab(cid, r)


def _toggle_production():
    st.session_state["portal_production"] = not st.session_state.get("portal_production", False)


def dev_portal_view(r):
    """Developer portal: the current system (animated replay of the selected briefing's run) or the proposed
    production architecture (static target design). Both are self-contained pages in assets/."""
    # Portal only: narrower page margins so the diagram and its explanation get the whole window.
    st.markdown("<style>.block-container { padding: .6rem .6rem 0; max-width: none; }</style>", unsafe_allow_html=True)
    production = st.session_state.get("portal_production", False)
    title, switch, back = st.columns([4, 1.3, 1.3], vertical_alignment="center")
    title.markdown('<div class="sec">Developer portal: '
                   f'{"production architecture (target)" if production else "how the backend builds a briefing"}'
                   '</div>', unsafe_allow_html=True)
    switch.button("Current system" if production else "Production architecture", on_click=_toggle_production,
                  width="stretch", icon=":material/account_tree:" if production else ":material/domain:",
                  help="**Production architecture**\n\nThe proposed company-wide target system: live data, access "
                       "control, caching and cost control, resilience, privacy and governance.")
    back.button("← Back to briefing", on_click=_toggle_portal, width="stretch")
    if production:
        components.html((ROOT / "assets" / "prod_architecture.html").read_text(encoding="utf-8"), height=760)
        return
    if r is None:
        st.info("No saved briefing for this client and trigger yet. Generate one: the portal replays a saved run, "
                "with its real timings and values.")
        return
    story = json.dumps(build_story(r, data()), ensure_ascii=False).replace("</", "<\\/")
    page = (ROOT / "assets" / "dev_portal.html").read_text(encoding="utf-8").replace("/*STORY*/null", story)
    # The page resizes its own frame to the window height (diagram and step panel side by side on one screen);
    # 760 is the fallback when the browser does not allow that.
    components.html(page, height=760)


def header(cid, trigger, r):
    """Name, trigger and one quiet line of account facts; the ID is one hover away. Downloads sit on the right."""
    c = data().clients.set_index("client_id").loc[cid]
    since = f"Customer since {c.customer_since:%Y}" if pd.notna(c.customer_since) else ""
    facts = " · ".join(str(x) for x in (c.segment, c.tier, c.country, f"Owner {c.account_owner}", since) if x)
    account = tip(f"Account ID: {cid}", "For looking the account up in CRM or contract systems.")
    context = r["evidence"].get("request", {}).get("rep_context") if r else ""
    banner = (f'<div class="hero"><h2>{html.escape(c.client_name)}</h2>'
              f'<div class="meta">{load_triggers()["triggers"][trigger]["label"]} briefing</div>'
              f'<div class="facts">{html.escape(facts)}{account}</div>'
              + (f'<div class="ask">Rep\'s context: “{html.escape(context)}”</div>' if context else "") + "</div>")
    if r is None:
        st.markdown(banner, unsafe_allow_html=True)
        return
    left, right = st.columns([5, 1.3], vertical_alignment="center")
    left.markdown(banner, unsafe_allow_html=True)
    with right:
        downloads(r)


@st.cache_data
def pdf_bytes(briefing_md: str) -> bytes:
    return briefing_pdf(briefing_md)


def downloads(r):
    """PDF first (what a rep shares); the raw files sit in one menu. Names carry the run, e.g. C001_renewal_…"""
    run_dir = r["path"]
    st.download_button("Download PDF", pdf_bytes(r["briefing"]), file_name=f"{run_dir.name}_briefing.pdf",
                       mime="application/pdf", type="primary", icon=":material/download:", key="dl_pdf",
                       width="stretch")
    files = [f for f in ("briefing.md", "evidence.json", "trace.jsonl", "quality.json") if (run_dir / f).exists()]
    with st.popover("Other files", width="stretch"):
        for name in files:
            st.download_button(name, (run_dir / name).read_text(encoding="utf-8"), key=f"dl_{name}",
                               file_name=f"{run_dir.name}_{name}", width="stretch")


def metric(col, label, value, note=""):
    """Metric card whose tooltip always opens with the full title, then the explanation, so a label that is still
    cut off on a narrow screen can be read on hover."""
    col.metric(label, value, help=f"**{label}**\n\n{note}" if note else f"**{label}**")


def kpi_row(evidence):
    cols = st.columns(6)
    for col, k in zip(cols, ui.kpis(evidence)):
        metric(col, k["label"], k["value"], k["note"])


def briefing_tab(r):
    body = r["briefing"].split("\n## ", 1)       # the header line is already in the banner above
    text = "## " + body[1] if len(body) > 1 else r["briefing"]
    with st.container(border=True):
        st.markdown(CITATION.sub(lambda m: f"`{m.group(1)}`", text).replace("\n## ", "\n#### ")
                    .replace("## ", "#### ", 1))


def checks_tab(r, a):
    """The verifier made visible: what the verifier did to the draft, and any citation traced to its source."""
    audit_section(a)
    section("Check any citation", "Pick a citation from the briefing to see the source row or the code "
                                  "calculation it rests on.")
    cites = ui.citations(r["briefing"])
    if cites:
        cite = st.selectbox("Citation", cites, label_visibility="collapsed")
        e = ui.explain_citation(cite, r["evidence"])
        st.caption("Source row from the data" if e["kind"] == "source row" else "Calculated by code from source rows")
        frame = pd.DataFrame(e["items"])
        st.dataframe(frame.T if e["kind"] == "source row" else frame, hide_index=e["kind"] != "source row")


def more_tab(cid, r):
    """Good-to-have detail, one page at a time, so none of it competes with the briefing."""
    pages = {"Consumption": lambda: usage_tab(cid, r["evidence"]), "Commercial": lambda: commercial_tab(r["evidence"]),
             "Evidence": lambda: evidence_tab(r["evidence"]), "Data quality": lambda: quality_tab(r["evidence"]),
             "Run trace": lambda: trace_tab(r), "Quality score": lambda: quality_panel(r.get("quality"))}
    page = st.radio("Page", list(pages), horizontal=True, key="more_page", label_visibility="collapsed")
    pages[page]()


def quality_panel(q):
    section("Quality score (rubric judge)", "A model scores the briefing 1–5 per criterion, each backed by a "
            "quote. Evaluation only: it never changes the briefing, and it is not validated against human ratings.")
    if not q:
        st.caption("Not scored yet: run `python -m evals.judge`.")
        return
    cols = st.columns(len(q["scores"]))
    for col, (name, s) in zip(cols, q["scores"].items()):
        metric(col, name.replace("_", " ").capitalize(), f"{s['score']}/5", f"“{s['quote']}” — {s['reason']}")
    st.markdown(f"**Strongest:** {q.get('strongest_point', '')}")
    st.markdown(f"**Biggest gap:** {q.get('biggest_gap', '')}")


def usage_tab(cid, evidence):
    frame = ui.usage_frame(data(), cid, AS_OF)
    if frame.empty:
        st.info("No usage data was received for this client.")
        return
    section("Consumption by product", "Per product, never added across products (units differ). Grey bars are "
            "months with no data received: unknown, not zero. Dashed line: included volume from the contract.")
    facts = ui.fact_index(evidence) if evidence else {}
    units = dict(zip(data().products["product_id"], data().products["usage_unit"]))
    groups = list(frame.groupby("product_id"))
    for i in range(0, len(groups), 2):                    # two charts per row
        for col, (product, f) in zip(st.columns(2), groups[i:i + 2]):
            with col, st.container(border=True):
                st.markdown(f"**{product}** · {units.get(product, 'units')}<br>" + _usage_badges(product, facts),
                            unsafe_allow_html=True)
                st.altair_chart(_usage_chart(f), width="stretch")


def _usage_badges(p, facts):
    out = []
    for key, label, kind in (("yoy_3m_pct", "vs same months last year", ""), ("vs_prev_3m_pct", "vs previous 3 months", ""),
                             ("utilisation_recent_pct", "utilisation", ""), ("overage_est_12m_eur", "est. overage 12m", "warn")):
        f = facts.get(f"usage_trend.{p}.{key}")
        if f:
            out.append(chip(f"{label}: {f['display']}", kind or "light"))
    if facts.get(f"usage_trend.{p}.seasonal_pattern"):
        out.append(chip("seasonal swing, not a trend", "ok"))
    return "".join(out)


def _usage_chart(f):
    base = alt.Chart(f).encode(x=alt.X("month:N", title=None, axis=alt.Axis(labelAngle=-45)))
    line = base.mark_line(color="#00798c").encode(y=alt.Y("units_used:Q", title="units used"))
    pts = base.mark_circle(size=55).encode(
        y="units_used:Q", color=alt.Color("status:N", scale=alt.Scale(domain=list(STATUS_COLOURS),
                                                                      range=list(STATUS_COLOURS.values())),
                                          legend=alt.Legend(orient="top", title=None)),
        tooltip=["month", "units_used", "included_units", "status", "usage_id"])
    inc = base.mark_line(strokeDash=[5, 4], color="#555").encode(y="included_units:Q")
    gaps = alt.Chart(f[f["status"] == "missing"]).mark_rule(color="#8d99ae", strokeWidth=6, opacity=0.5).encode(
        x="month:N", tooltip=[alt.Tooltip("month", title="no data received (unknown)")])
    return (gaps + line + inc + pts).properties(height=210)


def commercial_tab(evidence):
    left, right = st.columns(2, gap="large")
    with left:
        section("Contract & renewal position")
        _facts_table(ui.tool_facts(evidence, "contract_status"), "No contract data in this briefing.")
        section("Support health & notable tickets")
        _facts_table(ui.tool_facts(evidence, "support_summary"), "Support was not analysed for this trigger.")
    with right:
        section("White-space & expansion hypotheses", "Rule-based fit score (segment, peers, linked products, CRM, "
                "tickets). A ranking aid, not a prediction.")
        ws = ui.whitespace_rows(evidence)
        if ws:
            st.dataframe(pd.DataFrame(ws), hide_index=True)
        else:
            st.caption("No fitting products outside the current contract (or white-space not analysed).")
        vol = ui.volume_upsell_rows(evidence)
        if vol:
            st.markdown("**More volume on products already held**")
            st.dataframe(pd.DataFrame(vol), hide_index=True)
        section("Account meeting notes", "What people said, not facts: notes never override the structured data.")
        notes = ui.meeting_notes(evidence)
        for n in notes:
            stale = " · possibly out of date" if n.get("stale") else ""
            head = html.escape(f'{n["note_id"]} · {n["date"]} · {n["title"]} · {n["author"]}{stale}')
            st.markdown(f'<div class="note"><div class="h">{head}</div><div class="b">{html.escape(ui.clean_note_body(n["body"]))}</div>'
                        f'</div>', unsafe_allow_html=True)
        if not notes:
            st.caption("No meeting notes for this client.")


def _facts_table(rows, empty):
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    else:
        st.caption(empty)


def evidence_tab(evidence):
    section("Facts available to the writer", "The writer saw only each fact's ID and display text; the value was "
            "inserted by code after writing.")
    facts = pd.DataFrame([{"id": f["fact_id"], "tool": f["tool_call_id"], "fact": f["label"], "value": f["display"],
                           "sources": ", ".join(f["source_ids"][:4]) + (" …" if len(f["source_ids"]) > 4 else "")}
                          for f in evidence["facts"]])
    q = st.text_input("Filter facts", placeholder="e.g. STREAM, notice, csat")
    if q:
        facts = facts[facts.apply(lambda r: q.lower() in " ".join(map(str, r)).lower(), axis=1)]
    st.dataframe(facts, hide_index=True, height=420)
    notes = [f"**{t['tool']}**: {t['note']}" for t in evidence["tool_results"] if t.get("note")]
    if notes:
        st.markdown("**Nothing found / notes from tools**\n\n" + "\n".join(f"- {n}" for n in notes))


def audit_section(a):
    section("What the verifier did", "Failure policy: an L1/L3 rule failure gets one repair; still failing → "
            "removed. L2 unsupported → removed. L2 contradicted → turned into a question for the rep. Every removal "
            "is listed at the end of the briefing.")
    m = st.columns(6)
    metric(m[0], "First-draft rule problems", a["first_draft_violations"],
           "L1/L3 rule failures in the writer's first draft, before the one repair.")
    metric(m[1], "Repair used", "yes" if a["repaired"] else "no",
           "Whether the writer was asked once to fix the statements that failed the rules.")
    metric(m[2], "Removed by rules", len(a["removed"]), "Statements still failing L1/L3 after the repair, removed.")
    metric(m[3], "Removed by L2", sum(1 for x in a["l2"] if x["action"] == "removed"),
           "Statements the L2 claim check found unsupported by their cited evidence, removed.")
    metric(m[4], "Turned into questions", sum(1 for x in a["l2"] if x["action"] == "converted_to_question"),
           "Statements contradicted by the evidence, turned into questions for the rep.")
    metric(m[5], "Ungrounded numbers", len(a["ungrounded"]),
           "Numbers in the final briefing that do not match any tool fact (should be 0).")
    if a["first_draft_detail"]:
        st.markdown("**Problems in the first draft (fixed by the repair or removed)**")
        st.dataframe(pd.DataFrame(a["first_draft_detail"])[["level", "reason", "section", "text"]], hide_index=True)
    decisions = a["removed"] + a["l2"]
    if decisions:
        st.markdown("**Final decisions on statements**")
        st.dataframe(pd.DataFrame([{"action": d["action"].replace("_", " "), "level": d["level"],
                                    "section": d.get("section", ""), "reason": "; ".join(d["reasons"]),
                                    "statement (as drafted)": d["text"], "question": d.get("question", "")}
                                   for d in decisions]), hide_index=True)
    elif a["writer_mode"] == "llm":
        st.success("Every statement passed all checks.")


def quality_tab(evidence):
    conf = evidence["data_quality"]["data"].get("confidence", {})
    section("Confidence by area", "Computed from the data issues below, never judged by the model.")
    st.markdown("".join(chip(f"{CONF_ICON[v]} {k}: {v}", "light") for k, v in conf.items()), unsafe_allow_html=True)
    q = ui.quality_frame(evidence)
    if q.empty:
        st.success("No data quality issues found for this client.")
        return
    left, right = st.columns([1, 3])
    left.altair_chart(alt.Chart(q).mark_bar(color="#00798c").encode(
        x=alt.X("count():Q", title="issues"), y=alt.Y("dimension:N", title=None)).properties(height=180),
        width="stretch")
    right.dataframe(q, hide_index=True)


def trace_tab(r):
    totals = next((s for s in r["trace"] if s.get("step") == "summary"), {})
    m = st.columns(5)
    metric(m[0], "Total time", f"{totals.get('duration_ms', 0) / 1000:.1f}s", "Wall-clock time for the whole run.")
    metric(m[1], "Cost", f"${totals.get('cost_usd', 0):.3f}", "Model cost of the run, from token counts and list prices.")
    metric(m[2], "Tokens", f"{totals.get('input_tokens', 0) + totals.get('output_tokens', 0):,}",
           "Input plus output tokens across all model calls.")
    metric(m[3], "Model calls", totals.get("llm_calls", 0), "Planner, writer, repair and L2 claim-check calls.")
    metric(m[4], "Tool calls", totals.get("tool_calls", 0), "Deterministic analysis tools run (code, no model).")
    t = ui.trace_frame(r["trace"])
    if not t.empty:
        st.altair_chart(alt.Chart(t).mark_bar(height=14).encode(
            x=alt.X("start_ms:Q", title="milliseconds from start"), x2="end_ms:Q",
            y=alt.Y("name:N", sort=alt.EncodingSortField("start_ms"), title=None),
            color=alt.Color("kind:N", legend=alt.Legend(orient="top", title=None)),
            tooltip=["name", "kind", "duration_ms", "tokens", "cost_usd"]).properties(height=max(220, 24 * len(t))),
            width="stretch")
    plan = r["evidence"]["plan"]
    added = "; ".join(f"{x['name']} ({x['reason']})" if x.get("reason") else x["name"] for x in plan.get("added", []))
    st.markdown(f"**Plan:** {', '.join(plan['analyses'])}" + (f"  \n**Planner added:** {added}" if added else ""))
    st.caption("Prompts: " + ", ".join(f"{n} v{p['version']} ({p['sha']})"
                                        for n, p in r["evidence"].get("prompts", {}).items()))


# --- portfolio view -----------------------------------------------------------------------------
def portfolio_view():
    rows = portfolio_rows()
    df = pd.DataFrame(rows)
    total_arr = df["arr_eur"].fillna(0).sum()
    st.markdown(f"""<div class="hero"><h2>Portfolio Radar</h2>
        <div class="meta">{len(df)} accounts · €{total_arr:,.0f} ARR under management · as of {AS_OF:%Y-%m-%d}</div>
        <div class="ask">Rule-based triage, not a churn prediction: usage first, then contract and CRM, then CSAT.
        Risk outranks growth.</div></div>""", unsafe_allow_html=True)
    cols = st.columns(len(ORDER))
    for col, p in zip(cols, ORDER):
        sub = df[df["posture"] == p]
        col.markdown(f'<div class="pcard"><span class="tag {POSTURE_TAG[p]}">{p}</span><div class="n">{len(sub)}'
                     f'</div><div style="color:#64748b;font-size:.82rem">€{sub["arr_eur"].fillna(0).sum():,.0f} '
                     f'ARR</div></div>', unsafe_allow_html=True)
    pick = st.multiselect("Show", ORDER, default=ORDER)
    df = df[df["posture"].isin(pick)]
    colour = alt.Color("posture:N", scale=alt.Scale(domain=list(POSTURE_COLOURS), range=list(POSTURE_COLOURS.values())),
                       legend=alt.Legend(orient="top", title=None))
    chart_df = df.assign(arr=df["arr_eur"].fillna(0), notice=df["days_to_notice"].fillna(400).clip(-60, 400),
                         why=df["reasons"].map(lambda r: "; ".join(r) or "—"))
    left, right = st.columns(2, gap="large")
    with left, st.container(border=True):
        section("ARR by segment & posture")
        st.altair_chart(alt.Chart(chart_df).mark_bar().encode(
            x=alt.X("sum(arr):Q", title="ARR (EUR)"), y=alt.Y("segment:N", title=None, sort="-x"), color=colour,
            tooltip=["segment", "posture", alt.Tooltip("sum(arr):Q", format=",.0f", title="ARR")]
        ).properties(height=300), width="stretch")
    with right, st.container(border=True):
        section("Renewal horizon vs ARR")
        st.altair_chart(alt.Chart(chart_df).mark_circle(size=170, opacity=0.85).encode(
            x=alt.X("notice:Q", title="days to notice deadline (negative = passed; right edge = none / far)"),
            y=alt.Y("arr:Q", title="ARR (EUR)"), color=colour,
            tooltip=["client_name", "client_id", "posture", "why", alt.Tooltip("arr:Q", format=",.0f")]
        ).properties(height=300), width="stretch")
    section("Accounts")
    dash = lambda v, fmt="{}": fmt.format(v) if pd.notna(v) else "—"
    table = df.assign(why=df["reasons"].map(lambda r: "; ".join(r) or "—"),
                      arr=df["arr_eur"].map(lambda v: f"€{v:,.0f}" if pd.notna(v) and v else "—"),
                      days_to_notice=df["days_to_notice"].map(lambda v: dash(v, "{:.0f}")),
                      avg_csat=df["avg_csat"].map(lambda v: dash(v, "{:.1f}")))
    st.dataframe(table[["posture", "client_id", "client_name", "segment", "owner", "arr", "days_to_notice",
                        "avg_csat", "open_tickets", "data_issues", "why"]], hide_index=True, height=460)
    names = dict(zip(table["client_id"], table["client_name"]))
    st.selectbox("Open an account", [""] + list(table["client_id"]), key="open_target", on_change=_open_account,
                 format_func=lambda c: c and f"{c} · {names[c]}")


def _open_account():
    """Callback: runs before the next script run, so it may change the sidebar widgets' state."""
    target = st.session_state.get("open_target")
    if target:
        st.session_state["cid"], st.session_state["view"] = target, ACCOUNT
        st.session_state["last_cid"], st.session_state["client_note"] = target, None
        st.session_state["open_target"] = ""


# --- main ---------------------------------------------------------------------------------------
view, cid, trigger, context = sidebar()
if view == PORTFOLIO:
    portfolio_view()
else:
    account_view(cid, trigger, context)
