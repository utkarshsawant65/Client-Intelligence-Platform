"""Developer portal story: built only from a saved run, for any client/trigger, including the code-only fallback.
Every node and edge a step lights up must exist in the architecture drawn by assets/dev_portal.html."""
import json
import re

import pytest

from src import db, ui_data as ui
from src.config import OUTPUTS_DIR, ROOT
from src.llm import FakeLLM
from src.pipeline import Request, run
from src.pipeline_story import build_story
from tests.test_pipeline import fake_writer

needs_data = pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
STEPS = ["startup", "select", "run", "resolve", "quality", "planner", "gateway", "tools", "facts", "writer", "rules",
         "l2", "render", "ui"]
PAGE = (ROOT / "assets" / "dev_portal.html").read_text(encoding="utf-8")
NODE_IDS = set(re.findall(r"^\s+(\w+):\s+\[\d", PAGE, flags=re.M))
EDGE_IDS = {f"{a}-{b}" for a, b in re.findall(r'\["(\w+)","(\w+)",', PAGE)}


def _saved(tmp_path, llm, client="C001", trigger="at_risk"):
    result = run(Request(client=client, trigger=trigger, rep_context="How worried should I be?"), llm,
                 out_root=tmp_path)
    return ui.load_run(result.out_dir)


def _llm():
    return FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": fake_writer(),
                    "verifier_l2": {"verdicts": []}})


@needs_data
def test_story_has_every_step_with_real_values(tmp_path):
    r = _saved(tmp_path, _llm())
    story = build_story(r, db.load())
    assert [s["id"] for s in story["steps"]] == STEPS
    assert story["client"] == "Halden Bet" and story["total_ms"] > 0
    steps = {s["id"]: s for s in story["steps"]}
    assert ["Rep context", "How worried should I be?"] in steps["select"]["values"]
    assert ["clients rows", "25"] in steps["startup"]["values"]
    assert [t["name"] for t in steps["tools"]["items"]] == [t["tool"] for t in r["evidence"]["tool_results"]]
    assert sum(t["facts"] for t in steps["tools"]["items"]) == len(r["evidence"]["facts"])
    assert all(s["call"] and s["summary"] and s["details"] for s in story["steps"])
    json.dumps(story)                                           # must be serialisable for the page


def test_architecture_parsed_from_the_page():
    assert {"sqlite", "db", "data", "pipe", "llm", "claude", "writer", "verifier", "out"} <= NODE_IDS
    assert {"sqlite-db", "llm-claude", "tools-facts"} <= EDGE_IDS
    assert "/*STORY*/null" in PAGE


@needs_data
def test_every_highlighted_node_and_edge_exists_in_the_diagram(tmp_path):
    for s in build_story(_saved(tmp_path, _llm()), db.load())["steps"]:
        assert set(s["nodes"]) <= NODE_IDS, (s["id"], set(s["nodes"]) - NODE_IDS)
        assert set(s["edges"]) <= EDGE_IDS, (s["id"], set(s["edges"]) - EDGE_IDS)


@needs_data
def test_story_for_code_only_fallback_says_so(tmp_path):
    class NoWriter(FakeLLM):
        def call(self, step, *a, **k):
            if step == "writer":
                raise ConnectionError("model down")
            return super().call(step, *a, **k)
    llm = NoWriter({"planner": {"added_analyses": [], "emphasis": []}, "verifier_l2": {"verdicts": []}})
    steps = {s["id"]: s for s in build_story(_saved(tmp_path, llm), db.load())["steps"]}
    assert ["Writer", "failed → code-only fallback_draft()"] in steps["writer"]["values"]


@needs_data
@pytest.mark.parametrize("run_dir", sorted(p for p in OUTPUTS_DIR.iterdir() if (p / "evidence.json").exists()),
                         ids=lambda p: p.name)
def test_story_builds_for_every_saved_run(run_dir):
    assert [s["id"] for s in build_story(ui.load_run(run_dir), db.load())["steps"]] == STEPS
