"""Tests for support_summary, whitespace, meeting_notes, opportunities, client_profile (normal / empty / data issue)."""
import pytest

from src import db
from src.tools.client_profile import get_client_profile
from src.tools.meeting_notes import get_meeting_notes
from src.tools.opportunities import get_opportunities
from src.tools.support_summary import get_support_summary
from src.tools.whitespace import get_whitespace
from tests.fixtures import AS_OF, build, contract, line


def facts(r):
    return {f.key: f for f in r.facts}


def ticket(tid, opened, priority="P3", category="Latency", status="closed", closed="2026-10-20", csat="4",
           product="P1", client="CX"):
    return {"ticket_id": tid, "client_id": client, "product_id": product, "opened_date": opened,
            "closed_date": closed if status == "closed" else "", "status": status, "priority": priority,
            "category": category, "subject": f"subject {tid}", "csat_score": csat}


# ===== support_summary ============================================================
TICKETS = [ticket("T-1", "2026-10-01", "P1", "Outage", csat="2"), ticket("T-2", "2026-09-15", csat=""),
           ticket("T-3", "2026-08-01", status="open"), ticket("T-4", "2026-03-01", csat="5")]


def test_support_counts_csat_and_change():
    f = facts(get_support_summary("CX", build(support_tickets=TICKETS), AS_OF))
    assert f["tickets_in_window"].value == 3 and f["tickets_prev_window"].value == 1
    assert f["tickets_change_pct"].display == "+200.0%"
    assert f["priority.P1"].value == 1 and f["category.Outage"].value == 1
    assert f["open_tickets"].value == 1 and "ticket:T-3" in f["open_tickets"].source_ids
    assert f["avg_csat"].display == "2.0 / 5" and f["csat_answered"].display == "1 of 2 closed tickets"
    assert "ticket:T-1" in f["notable_tickets"].source_ids


def test_support_no_tickets():
    r = get_support_summary("CX", build(), AS_OF)
    assert r.none_found and "No support tickets" in r.note
    assert facts(r)["tickets_in_window"].value == 0 and "avg_csat" not in facts(r)


def test_support_all_csat_blank_reports_no_average():
    f = facts(get_support_summary("CX", build(support_tickets=[ticket("T-1", "2026-10-01", csat="")]), AS_OF))
    assert "avg_csat" not in f and f["csat_answered"].display == "0 of 1 closed tickets"


def test_support_duplicate_ticket_counted_once():
    t = ticket("T-1", "2026-10-01")
    f = facts(get_support_summary("CX", build(support_tickets=[t, t]), AS_OF))
    assert f["tickets_in_window"].value == 1


# ===== whitespace =================================================================
PRODUCTS = [
    {"product_id": "FEED", "product_name": "Data Feed", "typical_segments": "Book;Media", "description": "Feed.",
     "often_bought_with": "LIVEODDS", "list_price_from_eur": "100"},
    {"product_id": "LIVEODDS", "product_name": "Live Odds", "typical_segments": "Book",
     "description": "Live prices. Requires the Data Feed.", "often_bought_with": "FEED", "list_price_from_eur": "200"},
    {"product_id": "VIDEO", "product_name": "Video", "typical_segments": "Book;Media", "description": "Streams.",
     "often_bought_with": "", "list_price_from_eur": "300"},
    {"product_id": "FANS", "product_name": "Fans", "typical_segments": "Media", "description": "Dashboards.",
     "often_bought_with": "", "list_price_from_eur": "50"},
]
CLIENTS = [{"client_id": c, "client_name": c, "segment": s} for c, s in
           [("CX", "Book"), ("CA", "Book"), ("CB", "Book"), ("CM", "Media")]]
WS_CONTRACTS = [contract("K-X", "CX", "2025-01-01", "2026-12-31"), contract("K-A", "CA", "2025-01-01", "2026-12-31"),
                contract("K-B", "CB", "2025-01-01", "2026-12-31")]
WS_LINES = [line("L-1", "K-X", "FEED"), line("L-2", "K-A", "FEED"), line("L-3", "K-A", "VIDEO"),
            line("L-4", "K-B", "VIDEO"), line("L-5", "K-B", "LIVEODDS")]


def ws(lines=WS_LINES, **extra):
    return get_whitespace("CX", build(products=PRODUCTS, clients=CLIENTS, contracts=WS_CONTRACTS,
                                      contract_lines=lines, **extra), AS_OF)


def test_whitespace_candidates_with_evidence():
    r = ws()
    f = facts(r)
    assert set(r.data["candidates"]) == {"LIVEODDS", "VIDEO"}          # FANS: wrong segment; FEED: held
    assert f["VIDEO.peer_adoption"].display == "2 of 2 Book peers"
    assert f["LIVEODDS.related_to_held"].display == "often bought with Data Feed"
    assert "segment" in r.data["excluded"]["FANS"]


def test_whitespace_prerequisite_missing_excludes_product():
    r = ws(lines=[l for l in WS_LINES if l["line_id"] != "L-1"])       # CX no longer holds FEED
    assert "requires" in r.data["excluded"]["LIVEODDS"]


def test_whitespace_flags_recently_lost_and_interest_tickets():
    lost = {"opp_id": "O-1", "client_id": "CX", "opp_type": "cross_sell", "product_id": "VIDEO",
            "stage": "Closed Lost", "amount_eur": "300", "created_date": "2026-01-01",
            "expected_close_date": "2026-03-01", "next_step": "Lost - no budget"}
    f = facts(ws(crm_opportunities=[lost],
                 support_tickets=[ticket("T-9", "2026-09-01", product="VIDEO", category="Feature request")]))
    assert "opp:O-1" in f["VIDEO.recently_lost"].source_ids
    assert "ticket:T-9" in f["VIDEO.interest_tickets"].source_ids


def test_whitespace_unknown_client_is_none_found():
    assert get_whitespace("NOPE", build(products=PRODUCTS, clients=CLIENTS), AS_OF).none_found


# ===== meeting_notes ===============================================================
NOTES = [{"note_id": "N-1", "client_id": "CX", "meeting_date": "2026-10-07", "author": "A", "title": "Call",
          "body": "They are trialling another supplier."},
         {"note_id": "N-2", "client_id": "CX", "meeting_date": "2025-06-01", "author": "A", "title": "Review",
          "body": "All good."}]


def test_notes_sorted_newest_first_with_age():
    r = get_meeting_notes("CX", build(meeting_notes=NOTES), AS_OF)
    assert [n["note_id"] for n in r.data["notes"]] == ["N-1", "N-2"]
    f = facts(r)
    assert f["N-1.date"].display == "2026-10-07 (25 days ago)" and f["note_count"].value == 2
    assert r.data["notes"][1]["stale"] is True and r.data["notes"][0]["stale"] is False


def test_no_notes():
    r = get_meeting_notes("CX", build(), AS_OF)
    assert r.none_found and "No meeting notes" in r.note


def test_note_with_blank_body_is_kept_but_marked():
    r = get_meeting_notes("CX", build(meeting_notes=[{**NOTES[0], "body": ""}]), AS_OF)
    assert r.data["notes"][0]["body"] == "" and r.data["notes"][0]["empty"] is True


# ===== opportunities ================================================================
OPPS = [{"opp_id": "O-1", "client_id": "CX", "opp_type": "cross_sell", "product_id": "VIDEO", "stage": "Proposal",
         "amount_eur": "300", "created_date": "2026-08-01", "expected_close_date": "2026-12-31", "next_step": "x"},
        {"opp_id": "O-2", "client_id": "CX", "opp_type": "upsell", "product_id": "FEED", "stage": "Closed Won",
         "amount_eur": "50", "created_date": "2025-01-01", "expected_close_date": "2025-02-01", "next_step": "y"}]


def test_open_and_recent_opportunities():
    f = facts(get_opportunities("CX", build(crm_opportunities=OPPS), AS_OF))
    assert f["open_opportunity_count"].value == 1 and f["open_growth_pipeline_eur"].display == "€300"
    assert "O-1.summary" in f and "O-2.summary" not in f          # closed > 12 months ago


def test_no_opportunities():
    r = get_opportunities("CX", build(), AS_OF)
    assert r.none_found and facts(r)["open_opportunity_count"].value == 0


def test_opportunity_with_blank_amount_has_no_amount_in_summary():
    f = facts(get_opportunities("CX", build(crm_opportunities=[{**OPPS[0], "amount_eur": ""}]), AS_OF))
    assert "€" not in f["O-1.summary"].display


# ===== client_profile ===============================================================
def test_profile():
    data = build(clients=[{"client_id": "CX", "client_name": "X Ltd", "segment": "Book", "country": "GB",
                           "account_owner": "Sam", "customer_since": "2021-02-01", "tier": "Core"}])
    f = facts(get_client_profile("CX", data, AS_OF))
    assert f["client_name"].display == "X Ltd" and f["tenure_years"].display == "5 years"


def test_profile_unknown_client():
    assert get_client_profile("CX", build(), AS_OF).none_found


def test_profile_blank_customer_since_has_no_tenure():
    f = facts(get_client_profile("CX", build(clients=[{"client_id": "CX", "client_name": "X"}]), AS_OF))
    assert "tenure_years" not in f


# ===== real data ======================================================================
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_real_tools_run_for_every_client():
    data = db.load()
    for cid in data.clients["client_id"]:
        for tool in (get_support_summary, get_whitespace, get_meeting_notes, get_opportunities, get_client_profile):
            tool(cid, data, AS_OF)


@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_real_c002_whitespace_flags_recently_lost_fan_insights():
    f = facts(get_whitespace("C002", db.load(), AS_OF))
    assert "FAN_INSIGHTS.recently_lost" in f


# ===== whitespace: transparent fit score and volume upsell on held products =================
def test_fit_score_ranks_candidates_and_explains_tier():
    opp = {"opp_id": "O-7", "client_id": "CX", "opp_type": "cross_sell", "product_id": "LIVEODDS",
           "stage": "Proposal", "amount_eur": "200", "created_date": "2026-09-01", "expected_close_date": "2026-12-31"}
    r = ws(crm_opportunities=[opp])
    f = facts(r)
    assert r.data["candidates"][0] == "LIVEODDS"                         # open opp + linked product rank first
    assert f["LIVEODDS.fit_score"].value > f["VIDEO.fit_score"].value
    assert f["LIVEODDS.fit_score"].display.startswith("strong")
    assert "open CRM opportunity" in " ".join(r.data["fit"]["LIVEODDS"]["signals"])


def test_recent_loss_lowers_fit_score():
    lost = {"opp_id": "O-1", "client_id": "CX", "opp_type": "cross_sell", "product_id": "VIDEO",
            "stage": "Closed Lost", "amount_eur": "300", "created_date": "2026-01-01",
            "expected_close_date": "2026-03-01", "next_step": "Lost"}
    assert facts(ws(crm_opportunities=[lost]))["VIDEO.fit_score"].value < facts(ws())["VIDEO.fit_score"].value


def _usage(product, units, included="100"):
    from tests.fixtures import usage_series
    return usage_series("CX", product, "2024-11", "2026-10", units=str(units), included=included)


def test_volume_upsell_for_held_product_running_hot():
    f = facts(ws(usage_monthly=_usage("FEED", 130)))
    assert "FEED.volume_upsell" in f and "130.0%" in f["FEED.volume_upsell"].display


def test_no_volume_upsell_when_usage_is_declining_or_low():
    rows = _usage("FEED", 130)
    for r in rows[-3:]:
        r["units_used"] = "60"                                          # recent collapse: declining
    assert "FEED.volume_upsell" not in facts(ws(usage_monthly=rows))
    assert "FEED.volume_upsell" not in facts(ws(usage_monthly=_usage("FEED", 50)))
