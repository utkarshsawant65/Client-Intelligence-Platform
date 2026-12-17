"""The UI's data layer: everything the Streamlit app shows is computed here and tested without a browser."""
import pytest

from src import db
from src import ui_data as ui
from src.llm import FakeLLM
from src.pipeline import Request, run
from tests.fixtures import AS_OF, build
from tests.test_pipeline import fake_writer

needs_data = pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")


@pytest.fixture(scope="module")
def saved_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("outputs")
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(),
                   "verifier_l2": {"verdicts": []}})
    run(Request(client="C001", trigger="at_risk"), llm, out_root=out)
    return out


@needs_data
def test_saved_runs_are_listed_and_loaded(saved_run):
    runs = ui.list_runs(saved_run)
    assert ("C001", "at_risk") in runs
    r = ui.load_run(runs[("C001", "at_risk")])
    assert r["briefing"].startswith("# Halden Bet") and r["evidence"]["as_of"] == "2026-11-01" and r["trace"]


@needs_data
def test_kpis_come_from_facts(saved_run):
    r = ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")])
    k = {x["label"]: x for x in ui.kpis(r["evidence"])}
    assert k["Current ARR"]["value"] == "€752,000"
    assert k["Notice deadline"]["value"] == "in 31 days"
    assert k["CRM renewal vs ARR"]["value"] == "-28.0%"


@needs_data
def test_every_citation_can_be_explained(saved_run):
    r = ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")])
    cites = ui.citations(r["briefing"])
    assert "contracts:K-0002" in cites
    for c in cites:
        e = ui.explain_citation(c, r["evidence"])
        assert e["kind"] in {"source row", "computed"} and e["items"]


@needs_data
def test_audit_reports_grounding_and_policy(saved_run):
    a = ui.audit(ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")]))
    assert a["ungrounded"] == [] and a["final_violations"] == 0 and a["writer_mode"] == "llm"


@needs_data
def test_problems_empty_when_all_checks_pass_and_listed_when_not(saved_run):
    r = ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")])
    a = ui.audit(r)
    assert ui.problems(r, a) == []
    bad = {**a, "writer_mode": "fallback", "ungrounded": ["42"], "final_violations": 2}
    msgs = " ".join(ui.problems({**r, "evidence": {**r["evidence"], "model_fallbacks": [{"step": "writer"}]}}, bad))
    assert "code-only" in msgs and "42" in msgs and "2 statement(s)" in msgs and "local model" in msgs
    assert "L2" in " ".join(ui.problems(r, {**a, "l2_ran": False}))


@needs_data
def test_briefing_pdf_renders_every_character(saved_run):
    from src.briefing_pdf import briefing_pdf
    r = ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")])
    pdf = briefing_pdf(r["briefing"] + "\n\nSymbols: € “quoted” → ≥ –")
    assert pdf.startswith(b"%PDF") and len(pdf) > 5_000


def test_briefing_pdf_on_minimal_input():
    from src.briefing_pdf import briefing_pdf
    assert briefing_pdf("").startswith(b"%PDF")


def test_usage_frame_marks_missing_months_as_unknown_not_zero():
    rows = [{"usage_id": f"U-{m}", "client_id": "CX", "product_id": "P1", "month": m, "units_used": u,
             "included_units": "100", "source": "metering"}
            for m, u in [("2026-07", "0"), ("2026-08", "150"), ("2026-10", "90")]]
    f = ui.usage_frame(build(usage_monthly=rows), "CX", AS_OF).set_index("month")
    assert f.loc["2026-07", "status"] == "zero"
    assert f.loc["2026-08", "status"] == "over included"
    assert f.loc["2026-09", "status"] == "missing" and f["units_used"].isna()["2026-09"]
    assert f.loc["2026-10", "status"] == "reported"


def test_usage_frame_empty_client():
    assert ui.usage_frame(build(), "CX", AS_OF).empty


@needs_data
def test_trace_and_quality_frames(saved_run):
    r = ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")])
    t = ui.trace_frame(r["trace"])
    assert {"name", "start_ms", "end_ms", "kind"} <= set(t.columns) and (t["end_ms"] >= t["start_ms"]).all()
    assert ui.quality_frame(r["evidence"]).empty                       # C001 has no data issues


@needs_data
def test_quality_scores_load_when_present(saved_run):
    path = ui.list_runs(saved_run)[("C001", "at_risk")]
    assert ui.load_run(path)["quality"] is None
    (path / "quality.json").write_text('{"average": 3.8, "scores": {}}', encoding="utf-8")
    assert ui.load_run(path)["quality"]["average"] == 3.8


def test_list_runs_on_missing_folder(tmp_path):
    assert ui.list_runs(tmp_path / "nope") == {}


# --- Commercial tab helpers -------------------------------------------------------------------
@needs_data
def test_tool_facts_and_commercial_views(saved_run):
    ev = ui.load_run(ui.list_runs(saved_run)[("C001", "at_risk")])["evidence"]
    contract = ui.tool_facts(ev, "contract_status")
    assert any(r["fact"] == "Current ARR" and r["value"] == "€752,000" for r in contract)
    assert all(set(r) == {"fact", "value", "sources"} for r in contract)
    notes = ui.meeting_notes(ev)
    assert notes and notes[0]["note_id"] == "N-003"                   # newest first
    ws = ui.whitespace_rows(ev)
    assert ws == [] or {"product", "fit", "score", "why"} <= set(ws[0])


def test_commercial_helpers_on_missing_tools():
    ev = {"facts": [], "tool_results": []}
    assert ui.tool_facts(ev, "contract_status") == [] and ui.meeting_notes(ev) == [] and ui.whitespace_rows(ev) == []


def test_note_body_drops_repeated_header_lines_and_blank_runs():
    raw = "# Renewal pre-discussion: X\n\nDate: 2026-10-07\nAuthor: A\n\n\nAttendees: B.\n\n- Point one.\n- Point two."
    assert ui.clean_note_body(raw) == "Attendees: B.\n- Point one.\n- Point two."
