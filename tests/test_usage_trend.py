import pytest

from src import db
from src.tools.usage_trend import get_usage_trend
from tests.fixtures import AS_OF, build, usage_series

PRODUCTS = [{"product_id": "P1", "product_name": "Feed", "usage_unit": "calls"},
            {"product_id": "P2", "product_name": "Stream", "usage_unit": "hours"}]


def facts(r):
    return {f.key: f for f in r.facts}


def series(units_by_month, product="P1", included="100"):
    rows = []
    for n, (m, u) in enumerate(sorted(units_by_month.items())):
        rows.append({"usage_id": f"U-{product}-{n:03d}", "client_id": "CX", "product_id": product, "month": m,
                     "units_used": str(u), "included_units": included, "source": "metering"})
    return rows


FLAT = {m["month"]: 100 for m in usage_series("CX", "P1", "2024-11", "2026-10")}


def with_months(base, **changes):
    out = dict(base)
    out.update({k.replace("_", "-"): v for k, v in changes.items()})
    return out


# --- normal ---------------------------------------------------------------------
def test_year_on_year_and_previous_period_change():
    s = with_months(FLAT, **{"2026_08": 120, "2026_09": 120, "2026_10": 120})       # recent 360 vs 300
    f = facts(get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF))
    assert f["P1.recent_3m_units"].value == 360 and f["P1.recent_3m_units"].display == "360 calls"
    assert f["P1.yoy_3m_pct"].display == "+20.0%"
    assert f["P1.vs_prev_3m_pct"].display == "+20.0%"
    assert f["recent_window"].display == "Aug–Oct 2026" and f["year_ago_window"].display == "Aug–Oct 2025"
    assert len(f["P1.yoy_3m_pct"].source_ids) == 6                              # 3 recent + 3 year-ago rows


def test_utilisation_and_months_over_included():
    s = with_months(FLAT, **{"2026_10": 150, "2026_09": 130})
    f = facts(get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF))
    assert f["P1.utilisation_recent_pct"].display == "126.7%"                  # 380 / 300
    assert f["P1.months_over_included_12m"].value == 2
    assert f["P1.months_over_included_12m"].display == "2 of the last 12 months"


def test_products_are_never_added_together():
    rows = series(FLAT) + series(FLAT, product="P2")
    r = get_usage_trend("CX", build(usage_monthly=rows, products=PRODUCTS), AS_OF)
    assert not any(k.startswith("total") for k in facts(r))
    assert facts(r)["P2.recent_3m_units"].display == "300 hours"


def test_zero_usage_is_a_real_value():
    s = with_months(FLAT, **{"2026_08": 0, "2026_09": 0, "2026_10": 0})
    f = facts(get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF))
    assert f["P1.recent_3m_units"].value == 0 and f["P1.yoy_3m_pct"].display == "-100.0%"


def test_overage_estimate_uses_contract_overage_rate():
    from tests.fixtures import contract, line
    s = with_months(FLAT, **{"2026_10": 150, "2026_09": 130})                    # 50 + 30 units over 100
    lines = [{**line("L-1", "K-1", "P1", included="100"), "overage_rate_eur_per_unit": "2.5"}]
    data = build(usage_monthly=series(s), products=PRODUCTS, contracts=[contract("K-1", "CX", "2024-01-01", "2026-12-31")],
                 contract_lines=lines)
    f = facts(get_usage_trend("CX", data, AS_OF))
    assert f["P1.overage_est_12m_eur"].value == 200 and f["P1.overage_est_12m_eur"].display == "€200"
    assert "line:L-1" in f["P1.overage_est_12m_eur"].source_ids


def test_no_overage_estimate_without_a_rate():
    s = with_months(FLAT, **{"2026_10": 150})
    f = facts(get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF))
    assert "P1.overage_est_12m_eur" not in f and f["P1.months_over_included_12m"].value == 1


def test_seasonal_flag_when_quarter_moves_but_year_on_year_is_flat():
    seasonal = {m: (100 if m[5:] in ("08", "09", "10") else 140) for m in FLAT}   # same dip every year
    f = facts(get_usage_trend("CX", build(usage_monthly=series(seasonal), products=PRODUCTS), AS_OF))
    assert f["P1.yoy_3m_pct"].display == "+0.0%" and f["P1.vs_prev_3m_pct"].display == "-28.6%"
    assert f["P1.seasonal_pattern"].value is True


def test_no_seasonal_flag_for_a_real_decline():
    s = with_months(FLAT, **{"2026_08": 60, "2026_09": 60, "2026_10": 60})
    assert "P1.seasonal_pattern" not in facts(get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF))


# --- empty input ------------------------------------------------------------------
def test_no_usage_rows():
    r = get_usage_trend("CX", build(products=PRODUCTS), AS_OF)
    assert r.none_found and "No usage data" in r.note and r.facts == []


# --- data issues ------------------------------------------------------------------
def test_missing_month_in_window_blocks_that_comparison_only():
    s = {m: u for m, u in FLAT.items() if m != "2025-09"}                      # year-ago window incomplete
    r = get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF)
    f = facts(r)
    assert "P1.yoy_3m_pct" not in f and "P1.vs_prev_3m_pct" in f
    assert "2025-09" in r.data["products"]["P1"]["unavailable"]["yoy_3m_pct"]


def test_short_history_gives_no_trend():
    s = {"2026-09": 50, "2026-10": 60}
    r = get_usage_trend("CX", build(usage_monthly=series(s), products=PRODUCTS), AS_OF)
    f = facts(r)
    assert "P1.yoy_3m_pct" not in f and "P1.vs_prev_3m_pct" not in f
    assert f["P1.months_of_history"].value == 2
    assert "short history" in r.data["products"]["P1"]["unavailable"]["trend"]


def test_blank_included_units_gives_no_utilisation():
    rows = series(FLAT)
    for r_ in rows[-3:]:
        r_["included_units"] = ""
    f = facts(get_usage_trend("CX", build(usage_monthly=rows, products=PRODUCTS), AS_OF))
    assert "P1.utilisation_recent_pct" not in f


# --- metamorphic --------------------------------------------------------------------
def test_shuffled_input_gives_same_facts():
    rows = series(with_months(FLAT, **{"2026_10": 170}))
    a = get_usage_trend("CX", build(usage_monthly=rows, products=PRODUCTS), AS_OF)
    b = get_usage_trend("CX", build(usage_monthly=list(reversed(rows)), products=PRODUCTS), AS_OF)
    assert [f.model_dump() for f in a.facts] == [f.model_dump() for f in b.facts]


# --- real data -------------------------------------------------------------------------
@pytest.mark.skipif(not db.DB_PATH.exists(), reason="sample data not present")
def test_real_c004_short_history_has_no_trend():
    f = facts(get_usage_trend("C004", db.load(), AS_OF))
    assert "LIVE_DATA.yoy_3m_pct" not in f
