import pytest

from src import db
from src.portfolio import build_portfolio, posture

BASE = {"in_force": True, "declining": [], "growing": [], "avg_csat": 4.5, "crm_vs_arr_pct": None,
        "days_to_notice": 200, "volume_upsell": [], "strong_fit": []}


@pytest.mark.parametrize("changes,label", [
    ({}, "Steady"),
    ({"in_force": False}, "At risk"),
    ({"declining": ["LIVE_DATA"]}, "At risk"),
    ({"avg_csat": 2.5}, "At risk"),
    ({"crm_vs_arr_pct": -28.0}, "At risk"),
    ({"days_to_notice": 45}, "Renewal window"),
    ({"days_to_notice": -10}, "Renewal window"),            # deadline just passed: still act now
    ({"volume_upsell": ["STREAM"]}, "Expansion signal"),
    ({"strong_fit": ["WIDGETS"]}, "Expansion signal"),
    ({"declining": ["X"], "volume_upsell": ["Y"]}, "At risk"),  # risk outranks growth
])
def test_posture_rules(changes, label):
    got, reasons = posture({**BASE, **changes})
    assert got == label and (reasons or label == "Steady")


def test_missing_csat_is_not_treated_as_low():
    assert posture({**BASE, "avg_csat": None})[0] == "Steady"


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_real_portfolio_covers_all_clients():
    rows = build_portfolio(db.load())
    by_id = {r["client_id"]: r for r in rows}
    assert len(rows) == 25
    assert by_id["C001"]["posture"] == "At risk" and by_id["C007"]["posture"] == "At risk"
    assert rows[0]["posture"] == "At risk"                     # sorted by urgency
