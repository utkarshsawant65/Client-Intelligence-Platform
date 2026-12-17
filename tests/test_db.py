import pandas as pd
import pytest

from src import db


def usage_rows(*rows):
    cols = ["usage_id", "client_id", "product_id", "month", "units_used", "included_units", "source"]
    return pd.DataFrame([dict(zip(cols, r)) for r in rows], columns=cols)


BASE_USAGE = [
    ("U-1", "CX", "P1", "2026-08", "100", "200", "metering"),
    ("U-2", "CX", "P1", "2026-09", "0", "200", "metering"),
    ("U-3", "CX", "P1", "2026-10", "150", "", "metering"),
]


def prep(usage):
    return db.prepare({"usage_monthly": usage})


# --- normal case --------------------------------------------------------------
def test_casts_numbers_and_keeps_zero_as_zero():
    data = prep(usage_rows(*BASE_USAGE))
    u = data.usage.set_index("usage_id")
    assert u.loc["U-1", "units_used"] == 100
    assert u.loc["U-2", "units_used"] == 0          # recorded zero stays zero
    assert pd.isna(u.loc["U-3", "included_units"])  # blank -> missing, not zero
    assert data.issues == []


def test_dates_are_parsed():
    raw = {"contracts": pd.DataFrame([{
        "contract_id": "K-1", "client_id": "CX", "contract_type": "new", "start_date": "2025-01-01",
        "end_date": "2026-12-31", "term_months": "24", "auto_renew": "Y", "notice_period_days": "60",
        "arr_eur": "1000", "currency": "EUR", "status": "active", "signed_date": ""}])}
    k = db.prepare(raw).contracts.iloc[0]
    assert k["end_date"] == pd.Timestamp("2026-12-31")
    assert pd.isna(k["signed_date"])
    assert k["arr_eur"] == 1000


# --- empty input --------------------------------------------------------------
def test_empty_and_missing_tables_load_without_error():
    data = db.prepare({"usage_monthly": usage_rows()})
    assert data.usage.empty and data.contracts.empty and data.notes.empty
    assert "units_used" in data.usage.columns
    assert data.issues == []


# --- data issues ----------------------------------------------------------------
def test_identical_business_key_duplicate_is_dropped_and_logged():
    dup = ("U-9", "CX", "P1", "2026-08", "100", "200", "metering")
    data = prep(usage_rows(*BASE_USAGE, dup))
    assert len(data.usage) == 3
    assert "U-1" in set(data.usage["usage_id"])     # lowest ID kept
    [issue] = data.issues
    assert issue.kind == "duplicate_business_key"
    assert issue.client_id == "CX"
    assert set(issue.source_ids) == {"usage:U-1", "usage:U-9"}


def test_conflicting_duplicate_is_flagged_high():
    dup = ("U-9", "CX", "P1", "2026-08", "999", "200", "metering")
    data = prep(usage_rows(*BASE_USAGE, dup))
    [issue] = data.issues
    assert issue.kind == "conflicting_duplicate"
    assert issue.severity == "high"


def test_unparseable_number_becomes_missing_and_is_logged():
    bad = ("U-4", "CX", "P1", "2026-07", "abc", "200", "metering")
    data = prep(usage_rows(*BASE_USAGE, bad))
    assert pd.isna(data.usage.set_index("usage_id").loc["U-4", "units_used"])
    assert [i.kind for i in data.issues] == ["unparseable_value"]


# --- metamorphic --------------------------------------------------------------
def test_shuffling_rows_gives_identical_result():
    rows = [*BASE_USAGE, ("U-9", "CX", "P1", "2026-08", "100", "200", "metering")]
    a = prep(usage_rows(*rows))
    b = prep(usage_rows(*reversed(rows)))
    pd.testing.assert_frame_equal(a.usage, b.usage)
    assert a.issues == b.issues


def test_adding_a_duplicate_changes_only_the_issue_list():
    clean = prep(usage_rows(*BASE_USAGE))
    dirty = prep(usage_rows(*BASE_USAGE, ("U-9", "CX", "P1", "2026-09", "0", "200", "metering")))
    pd.testing.assert_frame_equal(clean.usage, dirty.usage)
    assert len(dirty.issues) == len(clean.issues) + 1


# --- real data smoke test -------------------------------------------------------
def test_exact_duplicate_primary_key_is_counted_once():
    rows = [*BASE_USAGE, BASE_USAGE[0]]
    data = prep(usage_rows(*rows))
    assert len(data.usage) == 3
    [issue] = data.issues
    assert issue.kind == "duplicate_primary_key"
    assert issue.source_ids == ["usage:U-1"]


# --- real data (client-specific expectations are allowed in tests only) -----------
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_real_data_known_duplicates_are_found():
    data = db.load()
    assert len(data.clients) == 25
    found = {(i.kind, tuple(i.source_ids)) for i in data.issues}
    assert ("duplicate_business_key", ("usage:U-00422", "usage:U-01991")) in found
    assert ("duplicate_primary_key", ("contracts:K-0010",)) in found
    assert ("duplicate_primary_key", ("ticket:T-0281",)) in found
    assert data.contracts["contract_id"].is_unique and data.tickets["ticket_id"].is_unique
