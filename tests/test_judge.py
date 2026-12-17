"""Quality judge (evaluation only): rubric scoring of finished briefings."""
import json

import pytest

from evals.judge import CRITERIA, judge_briefing, judge_runs
from src import db
from src.llm import FakeLLM
from src.pipeline import Request, run
from tests.test_pipeline import fake_writer


def verdict(score=4, drop=None):
    return {"scores": [{"criterion": c, "score": score, "quote": "Current ARR", "reason": "ok"}
                       for c in CRITERIA if c != drop],
            "strongest_point": "clear", "biggest_gap": "thin next steps"}


def test_scores_are_averaged_and_versioned():
    out = judge_briefing(FakeLLM({"judge": verdict(4)}), "## Headline\n- Current ARR is €1.", "renewal", "")
    assert out["average"] == 4.0 and set(out["scores"]) == set(CRITERIA)
    assert out["prompt_version"] == "1.0.0" and out["validated_against_humans"] is False


def test_missing_criterion_is_reported_not_invented():
    out = judge_briefing(FakeLLM({"judge": verdict(3, drop="honesty")}), "text", "renewal", "")
    assert "honesty" not in out["scores"] and out["missing"] == ["honesty"] and out["average"] == 3.0


def test_out_of_range_scores_are_rejected():
    bad = verdict(4)
    bad["scores"][0]["score"] = 9
    out = judge_briefing(FakeLLM({"judge": bad}), "text", "renewal", "")
    assert CRITERIA[0] in out["missing"]


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_judge_runs_writes_quality_files(tmp_path):
    llm = FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(),
                   "verifier_l2": {"verdicts": []}, "judge": verdict(4)})
    run(Request(client="C001", trigger="renewal"), llm, out_root=tmp_path)
    report = judge_runs(llm, [{"client": "C001", "trigger": "renewal"}], out_root=tmp_path,
                        report_path=tmp_path / "quality.md")
    assert json.loads((tmp_path / "C001_renewal" / "quality.json").read_text())["average"] == 4.0
    assert "not validated against human ratings" in report and "| C001 | renewal |" in report
