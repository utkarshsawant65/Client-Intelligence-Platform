"""Fact store, renderer, verifier (L1/L2/L3 + failure policy), planner and an end-to-end run with a fake LLM."""
import json
import re

import pytest

from evals.grounding import ungrounded_numbers
from src import db
from src.fact_store import FactStore
from src.llm import FakeLLM
from src.models import Fact, ToolResult
from src.pipeline import Request, run
from src.planner import make_plan
from src.render import substitute
from src.trace import Trace
from src.verifier import Document, l2_check, remove_violations, rule_violations


def store_with(*facts):
    s = FactStore()
    s.add(ToolResult(tool="t", call_id="t#1", client_id="CX", facts=list(facts),
                     source_ids=[x for f in facts for x in f.source_ids]))
    return s


ARR = Fact(key="arr", label="ARR", value=752000, display="€752,000", source_ids=["contracts:K-1"])
TREND = Fact(key="yoy", label="YoY", value=-12.5, display="-12.5%", source_ids=["usage:U-1", "usage:U-2", "usage:U-3"])


# --- fact store + render ----------------------------------------------------------------
def test_fact_ids_and_citations():
    s = store_with(ARR, TREND)
    assert [f["id"] for f in s.table()] == ["F1", "F2"]
    assert "value" not in s.table()[0]                               # writer never sees raw values
    assert substitute("ARR is {{F1}}.", s) == "ARR is €752,000 [contracts:K-1]."
    assert substitute("Usage fell {{F2}}.", s) == "Usage fell -12.5% [calc:t#1]."   # >2 sources -> tool call


# --- L1 / L3 --------------------------------------------------------------------------------
def violations(md, s=None):
    s = s or store_with(ARR, TREND)
    return rule_violations(Document(md), s, s.known_citations() | {"note:N-1"})


@pytest.mark.parametrize("md,reason", [
    ("## Headline\nARR is €752,000 [contracts:K-1].", "digit"),
    ("## Headline\nThe account looks healthy.", "no citation"),
    ("## Headline\nARR is {{F9}}.", "F9 does not exist"),
    ("## Headline\nSee the contract [contracts:K-999].", "not in the evidence"),
    ("## Headline\nThey are trialling a rival supplier [note:N-1].", None),          # attributed: ok
    ("## Headline\nA rival supplier is in use [note:N-1].", "stated as fact"),
    ("## Risks\nUsage will decline sharply {{F2}}.", "forecast"),
    ("## Risks\nThey complained last week [note:N-1].", "relative date"),
    ("## Risks\nThe outage happened yesterday {{F2}}.", "relative date"),
    ("## Recommended next steps\nThis week, call the head of trading about {{F1}}.", None),  # action timing: ok
    ("## Recommended next steps\nBook a review next month to discuss {{F1}}.", None),
    ("## Questions for the rep\nWhy did usage change?", None),                       # questions need no citation
    ("## Support\nThere were P1 outages {{F2}}.", None),                              # P1 is a label
])
def test_rule_checks(md, reason):
    found = " | ".join(v["reason"] for v in violations(md))
    assert (reason in found) if reason else found == ""


def test_removing_a_violation_keeps_the_rest_of_the_line():
    doc = Document("## Headline\n- ARR is {{F1}}. Usage is up 12% [calc:t#1].\n## Risks\n- Bad 5 [calc:t#1].")
    s = store_with(ARR, TREND)
    remove_violations(doc, rule_violations(doc, s, s.known_citations()))
    md = doc.markdown()
    assert "- ARR is {{F1}}." in md and "12%" not in md
    assert "## Risks\n- Nothing in this section could be verified" in md


# --- L2 policy --------------------------------------------------------------------------------
def test_l2_removes_unsupported_and_turns_contradicted_into_question():
    s = store_with(ARR, TREND)
    doc = Document("## Headline\n- ARR is {{F1}}.\n- Usage is growing fast {{F2}}.\n- They love us [note:N-1].\n"
                   "## Questions for the rep\n- Anything else?")
    claims = {c.text: c.id for c in doc.claims()}
    llm = FakeLLM({"verifier_l2": {"verdicts": [
        {"claim_id": claims["Usage is growing fast {{F2}}."], "verdict": "contradicted",
         "reason": "usage fell", "question": "Why has usage fallen when the client describes growth?"},
        {"claim_id": claims["They love us [note:N-1]."], "verdict": "unsupported", "reason": "overstated",
         "question": ""}]}})
    report = l2_check(doc, s, None, llm, Trace("t"), lambda text: {})
    md = doc.markdown()
    assert "ARR is {{F1}}." in md and "growing fast" not in md and "love us" not in md
    assert "- Why has usage fallen when the client describes growth?" in md.split("## Questions for the rep")[1]
    assert {r["action"] for r in report} == {"removed", "converted_to_question"}


# --- planner ----------------------------------------------------------------------------------
def test_planner_config_only_without_llm():
    plan = make_plan("upsell")
    assert "whitespace" in plan.analyses and "client_profile" in plan.analyses and plan.added == []


def test_planner_llm_may_only_add_optional_analyses():
    llm = FakeLLM({"planner": {"added_analyses": [{"name": "whitespace", "reason": "rep asks what to propose"},
                                                  {"name": "delete_everything", "reason": "x"}],
                               "emphasis": ["Lead with price"]}})
    plan = make_plan("renewal", "what should I propose?", llm, Trace("t"))
    assert "whitespace" in plan.analyses and [r["name"] for r in plan.rejected] == ["delete_everything"]
    assert "contract_status" in plan.analyses and "Lead with price" in plan.emphasis


def test_unknown_trigger_is_rejected():
    with pytest.raises(ValueError):
        make_plan("churn_party")


# --- end to end with a fake LLM -----------------------------------------------------------------
def fake_writer(stray_digit_first=False):
    calls = {"n": 0}

    def write(user: str) -> str:
        calls["n"] += 1
        payload = json.loads(user.split("\n\nYour previous draft")[0])
        facts = {f["key"]: f["id"] for f in payload["fact_table"]}
        lines = []
        for section in payload["sections"]:
            lines.append(f"## {section}")
            if section == "Questions for the rep":
                lines.append("- What has changed for the client?")
            elif "arr_eur" in facts:
                lines.append(f"- Current ARR is {{{{{facts['arr_eur']}}}}}.")
            else:
                lines.append(f"- The client is in the {{{{{facts['segment']}}}}} segment.")
        if stray_digit_first and calls["n"] == 1:
            lines.append("- Usage dropped 40% this year [calc:usage_trend#1].")
        return "\n".join(lines)
    return write


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
@pytest.mark.parametrize("trigger", ["renewal", "meeting_prep", "upsell", "at_risk"])
def test_end_to_end_with_fake_llm(tmp_path, trigger):
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(),
                   "verifier_l2": {"verdicts": []}})
    result = run(Request(client="Halden Bet", trigger=trigger), llm, out_root=tmp_path)
    assert result.status == "ok"
    out = result.out_dir
    briefing = (out / "briefing.md").read_text(encoding="utf-8")
    evidence = json.loads((out / "evidence.json").read_text(encoding="utf-8"))
    assert "## Data gaps and confidence" in briefing and "€752,000 [contracts:K-0002]" in briefing
    assert ungrounded_numbers(briefing, evidence) == []
    trace = [json.loads(l) for l in (out / "trace.jsonl").read_text().splitlines()]
    assert trace[-1]["step"] == "summary" and trace[-1]["tool_calls"] >= 5


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_stray_digit_triggers_one_repair(tmp_path):
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(stray_digit_first=True),
                   "verifier_l2": {"verdicts": []}})
    result = run(Request(client="C001", trigger="at_risk"), llm, out_root=tmp_path)
    evidence = json.loads((result.out_dir / "evidence.json").read_text(encoding="utf-8"))
    assert len(evidence["verifier"]["drafts"]) == 2 and evidence["verifier"]["removed"] == []
    assert "40%" not in (result.out_dir / "briefing.md").read_text(encoding="utf-8")


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_ambiguous_client_stops_without_output(tmp_path):
    llm = FakeLLM({})
    result = run(Request(client="Bet", trigger="at_risk"), llm, out_root=tmp_path)
    assert result.status == "ambiguous" and result.out_dir is None and len(result.resolution["candidates"]) >= 2


# --- grounding check itself ----------------------------------------------------------------
def test_grounding_check_catches_invented_number():
    evidence = {"facts": [{"display": "€752,000", "value": 752000}], "as_of": "2026-11-01"}
    assert ungrounded_numbers("ARR €752,000 [contracts:K-0002] as of 2026-11-01.", evidence) == []
    assert ungrounded_numbers("ARR €752,000, up 15%.", evidence) == ["15"]
    assert ungrounded_numbers("Text", {"verifier": {"drafts": ["up 15%"]}}) == []
    assert ungrounded_numbers("up 15%", {"verifier": {"drafts": ["up 15%"]}}) == ["15"]   # drafts never ground


# --- transparency of the failure policy and data-quality dimensions -------------------------
def test_removed_statements_are_listed_in_data_gaps_without_their_text():
    from src.render import data_gaps
    removals = [{"level": "L2", "section": "Usage trend", "action": "removed", "text": "Usage up 99%"},
                {"level": "L2", "section": "Risks", "action": "converted_to_question", "text": "x"}]
    md = data_gaps([], {"usage": "high"}, {"usage"}, [], removals)
    assert "removed from *Usage trend* because the cited evidence does not support it" in md
    assert "turned into a question" in md and "99" not in md          # unverified text never shown


def test_data_issues_carry_a_standard_dimension():
    from src.models import DataIssue
    assert DataIssue(kind="missing_month", severity="medium", message="m", table="t").dimension == "completeness"
    assert DataIssue(kind="duplicate_business_key", severity="low", message="m", table="t").dimension == "uniqueness"


# --- fallback when the model is unavailable ------------------------------------------------
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_writer_failure_falls_back_to_a_code_only_briefing(tmp_path):
    def broken(_user):
        raise RuntimeError("API unavailable")
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": broken,
                   "verifier_l2": {"verdicts": []}})
    result = run(Request(client="C001", trigger="renewal"), llm, out_root=tmp_path)
    briefing = (result.out_dir / "briefing.md").read_text(encoding="utf-8")
    evidence = json.loads((result.out_dir / "evidence.json").read_text(encoding="utf-8"))
    assert result.status == "ok" and evidence["verifier"]["writer_mode"] == "fallback"
    assert "language model was not available" in briefing and "€752,000 [contracts:K-0002]" in briefing
    assert "## Data gaps and confidence" in briefing and ungrounded_numbers(briefing, evidence) == []


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_l2_failure_keeps_the_rule_checked_draft_and_says_so(tmp_path):
    def broken(_user):
        raise ConnectionError("network down")
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(), "verifier_l2": broken})
    result = run(Request(client="C001", trigger="renewal"), llm, out_root=tmp_path)
    briefing = (result.out_dir / "briefing.md").read_text(encoding="utf-8")
    v = json.loads((result.out_dir / "evidence.json").read_text(encoding="utf-8"))["verifier"]
    assert v["writer_mode"] == "llm" and v["l2_ran"] is False and "network down" in v["l2_error"]
    assert "Current ARR is €752,000" in briefing                       # the model's draft was kept
    assert "claim check (L2) could not run" in briefing


def test_fallback_does_not_repeat_facts_across_sections():
    from src.writer import fallback_draft
    s = store_with(ARR, TREND)
    md = fallback_draft({"sections": ["Headline", "Risk signals", "Contract position"]}, s)
    assert md.count("{{F1}}") <= 1


# --- weak model output: structure rule, usability gate, grouped removal notes -------------------
def test_text_outside_any_section_is_a_violation():
    found = " | ".join(v["reason"] for v in violations("* `cite_as`: see [contracts:K-1]\n## Headline\nARR is {{F1}}."))
    assert "outside the planned sections" in found


def test_identical_removal_lines_are_grouped():
    from src.render import data_gaps
    same = {"level": "L1", "section": "Risks", "action": "removed", "text": "x"}
    md = data_gaps([], {"usage": "high"}, {"usage"}, [], [same, dict(same), dict(same)])
    assert md.count("removed from *Risks*") == 1 and "Statements were removed" in md


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_unusable_model_output_falls_back_to_code_only(tmp_path):
    junk = "Here is the JSON schema you gave me: cite_as, date_fact, title."       # no sections, nothing usable
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": junk, "verifier_l2": {"verdicts": []}})
    result = run(Request(client="C001", trigger="renewal"), llm, out_root=tmp_path)
    v = json.loads((result.out_dir / "evidence.json").read_text(encoding="utf-8"))["verifier"]
    briefing = (result.out_dir / "briefing.md").read_text(encoding="utf-8")
    assert v["writer_mode"] == "fallback" and "unusable" in v["writer_error"]
    assert "€752,000 [contracts:K-0002]" in briefing and "cite_as" not in briefing


def test_repeated_citations_in_a_sentence_are_shown_once():
    from src.render import declutter_citations
    line = "- Contract ends 2027-01-31 [contracts:K-1] (in 91 days [contracts:K-1]) at €1 [contracts:K-1] [opp:O-1]."
    assert declutter_citations(line) == "- Contract ends 2027-01-31 (in 91 days) at €1 [contracts:K-1] [opp:O-1]."
    two = "ARR is €1 [contracts:K-1]. It ends soon [contracts:K-1]."         # separate sentences keep their own
    assert declutter_citations(two) == two
