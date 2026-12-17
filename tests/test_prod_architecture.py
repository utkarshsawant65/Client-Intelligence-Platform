"""The production architecture page (assets/prod_architecture.html) is static content: its zones, components,
connections and walkthrough live in one JSON block. These tests keep that content consistent, so a typo cannot
silently highlight nothing or draw an arrow to a missing box."""
import json
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parents[1] / "assets" / "prod_architecture.html").read_text(encoding="utf-8")
SPEC = json.loads(re.search(r'<script type="application/json" id="arch">(.*?)</script>', PAGE, re.S).group(1))
NODES, EDGES, STEPS, KINDS = SPEC["nodes"], SPEC["edges"], SPEC["steps"], SPEC["kinds"]
EDGE_IDS = {f"{e[0]}-{e[1]}" for e in EDGES}
TAGS = {"cost", "speed", "privacy", "security", "reliability", "quality", "scale"}


def test_every_component_has_a_known_kind_and_fits_the_canvas():
    for nid, (x, y, w, h, kind, title, subtitle) in NODES.items():
        assert kind in KINDS, nid
        assert 0 <= x and x + w <= SPEC["W"] and 0 <= y and y + h <= SPEC["H"], nid
        assert title and subtitle, nid


def test_every_connection_joins_two_components_and_is_unique():
    assert len(EDGE_IDS) == len(EDGES)
    for a, b, *_ in EDGES:
        assert a in NODES and b in NODES, (a, b)


def test_every_step_highlights_only_what_exists_and_is_complete():
    assert len({s["id"] for s in STEPS}) == len(STEPS)
    for s in STEPS:
        assert set(s["nodes"]) <= set(NODES), (s["id"], set(s["nodes"]) - set(NODES))
        assert set(s["edges"]) <= EDGE_IDS, (s["id"], set(s["edges"]) - EDGE_IDS)
        assert s["kind"] in KINDS and s["today"] and s["summary"] and s["points"], s["id"]
        assert s["choices"] and {tag for tag, _ in s["choices"]} <= TAGS, s["id"]


def test_the_walkthrough_covers_cost_time_privacy_and_failure_handling():
    ids = {s["id"] for s in STEPS}
    assert {"access", "data", "rag", "cache", "resume", "gateway", "guardrails", "logs", "errors", "dr", "risks",
            "privacy", "levers"} <= ids
    tags = {tag for s in STEPS for tag, _ in s["choices"]}
    assert {"cost", "speed", "privacy", "reliability"} <= tags


def test_no_component_is_left_out_of_the_walkthrough():
    shown = {n for s in STEPS for n in s["nodes"]}
    assert set(NODES) <= shown, set(NODES) - shown
