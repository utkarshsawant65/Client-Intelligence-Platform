import pytest

from src import db
from src.tools.contract_status import get_contract_status
from tests.fixtures import AS_OF, build, contract, line


def facts(result):
    return {f.key: f for f in result.facts}


PREV = contract("K-1", "CX", "2023-01-01", "2024-12-31", status="expired", arr="1000")
CUR = contract("K-2", "CX", "2025-01-01", "2026-12-31", status="active", arr="1100", notice="60", auto="Y")
LINES = [line("L-1", "K-1", "P1", fee="1000"), line("L-2", "K-2", "P1", fee="700"), line("L-3", "K-2", "P2", fee="400")]
RENEWAL_OPP = {"opp_id": "O-1", "client_id": "CX", "opp_type": "renewal", "stage": "Proposal",
               "amount_eur": "990", "created_date": "2026-09-01", "expected_close_date": "2026-12-15"}


# --- normal ---------------------------------------------------------------------
def test_contract_in_force_with_deadlines():
    f = facts(get_contract_status("CX", build(contracts=[PREV, CUR], contract_lines=LINES), AS_OF))
    assert f["contract_in_force"].value is True
    assert f["arr_eur"].display == "€1,100"
    assert f["end_date"].display == "2026-12-31"
    assert f["days_to_end"].value == 60 and f["days_to_end"].display == "in 60 days"
    assert f["notice_deadline"].display == "2026-11-01"          # end - 60 days
    assert f["days_to_notice_deadline"].value == 0
    assert f["auto_renew"].value is True
    assert f["products"].value == ["P1", "P2"]
    assert "contracts:K-2" in f["arr_eur"].source_ids


def test_arr_change_at_last_renewal():
    f = facts(get_contract_status("CX", build(contracts=[PREV, CUR], contract_lines=LINES), AS_OF))
    assert f["arr_change_at_last_renewal_eur"].display == "+€100"
    assert f["arr_change_at_last_renewal_pct"].display == "+10.0%"
    assert set(f["arr_change_at_last_renewal_pct"].source_ids) == {"contracts:K-1", "contracts:K-2"}


def test_crm_renewal_amount_compared_with_current_arr():
    data = build(contracts=[PREV, CUR], contract_lines=LINES, crm_opportunities=[RENEWAL_OPP])
    f = facts(get_contract_status("CX", data, AS_OF))
    assert f["crm_renewal_amount_eur"].display == "€990"
    assert f["crm_renewal_vs_arr_pct"].display == "-10.0%"
    assert "opp:O-1" in f["crm_renewal_vs_arr_pct"].source_ids


def test_notice_deadline_passed_is_negative():
    late = contract("K-2", "CX", "2025-01-01", "2026-11-20", notice="90")
    f = facts(get_contract_status("CX", build(contracts=[late]), AS_OF))
    assert f["days_to_notice_deadline"].value < 0
    assert f["days_to_notice_deadline"].display.endswith("days ago")


# --- empty input ------------------------------------------------------------------
def test_no_contracts_at_all():
    r = get_contract_status("CX", build(), AS_OF)
    assert r.none_found and "No contracts" in r.note
    assert facts(r)["contract_in_force"].value is False


# --- data issue / edge cases ---------------------------------------------------------
def test_pending_signature_is_not_in_force():
    ended = contract("K-1", "CX", "2024-10-01", "2026-09-30", status="expired", arr="1000", auto="N")
    pending = contract("K-2", "CX", "2026-10-01", "2028-09-30", status="pending_signature", arr="900", signed="")
    f = facts(get_contract_status("CX", build(contracts=[ended, pending]), AS_OF))
    assert f["contract_in_force"].value is False
    assert f["pending_contract_id"].value == "K-2"
    assert f["pending_arr_eur"].display == "€900"
    assert f["last_contract_end_date"].display == "2026-09-30"
    assert f["days_since_last_contract_end"].value == 32
    assert f["last_contract_auto_renew"].value is False                     # ended, did not roll over
    assert f["last_contract_notice_period_days"].display == "60 days"
    assert "arr_eur" not in f                                   # no ARR in force: not reported as current


def test_active_status_with_past_dates_is_not_in_force():
    stale = contract("K-2", "CX", "2024-01-01", "2025-12-31", status="active")
    f = facts(get_contract_status("CX", build(contracts=[stale]), AS_OF))
    assert f["contract_in_force"].value is False


# --- real data -------------------------------------------------------------------------
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_real_c007_has_no_contract_in_force_and_a_pending_renewal():
    f = facts(get_contract_status("C007", db.load(), AS_OF))
    assert f["contract_in_force"].value is False and f["pending_contract_id"].value == "K-0045"
