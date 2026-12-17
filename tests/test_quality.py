import pytest

from src import db
from src.quality import check_data_quality, confidence_by_section
from tests.fixtures import AS_OF, build, contract, line, usage_series

CLEAN = dict(
    clients=[{"client_id": "CX", "client_name": "X", "customer_since": "2020-01-01"}],
    contracts=[contract("K-1", "CX", "2025-01-01", "2026-12-31", arr="1000")],
    contract_lines=[line("L-1", "K-1", "P1", fee="1000")],
    usage_monthly=usage_series("CX", "P1", "2025-01", "2026-10"),
)


def kinds(result):
    return sorted(i.kind for i in result.issues)


def run(**tables):
    return check_data_quality("CX", build(**tables), AS_OF)


# --- normal ---------------------------------------------------------------------
def test_clean_client_has_no_issues_and_high_confidence():
    r = run(**CLEAN)
    assert r.issues == [] and not r.none_found
    assert set(confidence_by_section(r.issues).values()) == {"high"}


# --- empty input ------------------------------------------------------------------
def test_client_with_no_data_does_not_crash():
    r = check_data_quality("CX", build(), AS_OF)
    assert kinds(r) == ["no_usage_data"]


# --- data issues --------------------------------------------------------------------
def test_internal_missing_month_is_unknown_not_zero():
    r = run(**{**CLEAN, "usage_monthly": usage_series("CX", "P1", "2025-01", "2026-10", skip={"2026-03"})})
    [issue] = r.issues
    assert issue.kind == "missing_month" and "2026-03" in issue.message
    assert "usage" in issue.sections


def test_trailing_missing_months_are_detected():
    r = run(**{**CLEAN, "usage_monthly": usage_series("CX", "P1", "2025-01", "2026-08")})
    [issue] = r.issues
    assert issue.kind == "missing_month" and "2026-09" in issue.message and "2026-10" in issue.message


def test_short_history_lowers_usage_confidence():
    r = run(**{**CLEAN, "usage_monthly": usage_series("CX", "P1", "2026-09", "2026-10")})
    assert kinds(r) == ["short_history"]
    assert confidence_by_section(r.issues)["usage"] == "low"


def test_blank_included_units_means_no_contract_coverage():
    rows = usage_series("CX", "P1", "2025-01", "2026-10")
    rows[-1]["included_units"] = ""
    r = run(**{**CLEAN, "usage_monthly": rows})
    [issue] = r.issues
    assert issue.kind == "no_contract_coverage" and issue.source_ids == [f"usage:{rows[-1]['usage_id']}"]


def test_status_contradicting_dates_is_a_conflict():
    r = run(**{**CLEAN, "contracts": [contract("K-1", "CX", "2024-01-01", "2025-12-31", status="active")]})
    assert "status_date_conflict" in kinds(r)


def test_arr_not_matching_line_fees_is_a_conflict():
    r = run(**{**CLEAN, "contracts": [contract("K-1", "CX", "2025-01-01", "2026-12-31", arr="5000")]})
    assert kinds(r) == ["arr_mismatch"]


def test_open_crm_opportunity_past_close_date_is_stale():
    opp = {"opp_id": "O-1", "client_id": "CX", "opp_type": "renewal", "stage": "Negotiation",
           "amount_eur": "900", "created_date": "2026-06-01", "expected_close_date": "2026-09-30"}
    r = run(**CLEAN, crm_opportunities=[opp])
    assert kinds(r) == ["stale_crm_opportunity"]


def test_loader_duplicates_are_included_for_the_client():
    rows = usage_series("CX", "P1", "2025-01", "2026-10")
    r = run(**{**CLEAN, "usage_monthly": rows + [{**rows[0], "usage_id": "U-ZZZ"}]})
    assert kinds(r) == ["duplicate_business_key"]


def test_other_clients_issues_are_not_included():
    other = usage_series("CY", "P1", "2026-09", "2026-10")
    r = run(**{**CLEAN, "usage_monthly": CLEAN["usage_monthly"] + other})
    assert r.issues == []


# --- metamorphic --------------------------------------------------------------------
@pytest.mark.parametrize("month", ["2025-06", "2026-01", "2026-05"])
def test_removing_one_month_adds_exactly_one_missing_month_issue(month):
    r = run(**{**CLEAN, "usage_monthly": usage_series("CX", "P1", "2025-01", "2026-10", skip={month})})
    assert kinds(r) == ["missing_month"] and month in r.issues[0].message


# --- real data (client-specific expectations live in tests only) ---------------------
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
@pytest.mark.parametrize("client,expected", [
    ("C004", "short_history"), ("C005", "missing_month"), ("C006", "duplicate_business_key"),
    ("C007", "no_contract_coverage"), ("C007", "stale_crm_opportunity"),
])
def test_real_data_known_issues(client, expected):
    r = check_data_quality(client, db.load(), AS_OF)
    assert expected in kinds(r)
