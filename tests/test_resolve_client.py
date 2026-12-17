import pandas as pd
import pytest

from src import db
from src.tools.resolve_client import resolve_client

CLIENTS = pd.DataFrame({
    "client_id": ["C001", "C002", "C003", "C004"],
    "client_name": ["Alder Bet", "Birch Media", "Cedar Football League", "Dunmore Bet"],
})


# --- normal ---------------------------------------------------------------------
@pytest.mark.parametrize("query,expected", [
    ("C002", "C002"), ("c002 ", "C002"),                  # ID, case/space-insensitive
    ("Birch Media", "C002"), ("birch media", "C002"),     # exact name
    ("Cedar League", "C003"),                             # informal short name
    ("Alder Bet plc", "C001"),                            # legal suffix
    ("Birch Medai", "C002"),                              # typo
])
def test_resolves(query, expected):
    r = resolve_client(query, CLIENTS)
    assert r.status == "resolved" and r.client_id == expected
    assert 0 < r.confidence <= 1


def test_id_match_has_full_confidence():
    assert resolve_client("C003", CLIENTS).confidence == 1.0


# --- empty input ------------------------------------------------------------------
@pytest.mark.parametrize("query", ["", "   "])
def test_empty_query_is_not_found(query):
    r = resolve_client(query, CLIENTS)
    assert r.status == "not_found" and r.client_id is None


def test_empty_client_table_is_not_found():
    r = resolve_client("Birch Media", CLIENTS.iloc[0:0])
    assert r.status == "not_found" and r.candidates == []


# --- ambiguity / no match (never guess) -------------------------------------------
def test_ambiguous_query_returns_candidates_not_a_guess():
    r = resolve_client("Bet", CLIENTS)
    assert r.status == "ambiguous" and r.client_id is None
    assert {c.client_id for c in r.candidates} >= {"C001", "C004"}


def test_unrelated_name_is_not_found_with_suggestions():
    r = resolve_client("Zebra Holdings", CLIENTS)
    assert r.status == "not_found" and r.client_id is None


def test_unknown_id_is_not_found():
    assert resolve_client("C999", CLIENTS).status == "not_found"


# --- UI client box wording (src/ui_data.resolve_typed) ---------------------------------
def test_ui_typed_name_resolves_with_confidence():
    from src.ui_data import resolve_typed
    cid, note = resolve_typed("Cedar League", CLIENTS)
    assert cid == "C003" and "Cedar Football League · match" in note and "%" in note and "C003" not in note


@pytest.mark.parametrize("query,why", [("Bet", "ambiguous"), ("Zebra Holdings", "no match"), ("", "no match")])
def test_ui_typed_name_unsure_picks_nothing(query, why):
    from src.ui_data import resolve_typed
    cid, note = resolve_typed(query, CLIENTS)
    assert cid is None and why in note and "nothing was picked" in note


# --- real data: the five sample requests -------------------------------------------
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
@pytest.mark.parametrize("query,expected", [
    ("Halden Bet", "C001"), ("Corvane Media", "C002"), ("Brenmoor League", "C003"),
    ("Oakhurst Cricket Board", "C011"), ("C009", "C009"),
])
def test_sample_requests_resolve(query, expected):
    r = resolve_client(query, db.load().clients)
    assert (r.status, r.client_id) == ("resolved", expected)
