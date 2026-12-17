"""Usage trend per product. Never sums across products (units differ).

Main comparison: last 3 complete months vs the same 3 months a year earlier (sports usage is seasonal).
Secondary: vs the previous 3 months. A window with any missing month is not computed (missing != zero).
"""
from datetime import date

import pandas as pd

from src.config import AS_OF, MIN_MONTHS_FOR_TREND, TREND_WINDOW_MONTHS
from src.db import Data
from src.models import ToolResult
from src.months import last_complete_month, month_range, shift
from src.tools.common import change_pct, eur, fact, pct, pct_change

TOOL = "usage_trend"
SEASONAL_PREV_MIN_PCT = 15.0   # a quarter-on-quarter move at least this big ...
SEASONAL_YOY_MAX_PCT = 10.0    # ... with a year-on-year change below this is labelled seasonal, not a trend


def get_usage_trend(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1,
                    product_id: str | None = None) -> ToolResult:
    u = data.usage[data.usage["client_id"] == client_id]
    if product_id:
        u = u[u["product_id"] == product_id]
    call_id = f"{TOOL}#{call_n}"
    if u.empty:
        return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, none_found=True,
                          note="No usage data found for this client.")
    w = _windows(as_of)
    facts, detail = _window_facts(w), {}
    for product, s in u.groupby("product_id", sort=True):
        rates = _overage_rates(client_id, product, data)
        f, d = _product(product, s.set_index("month").sort_index(), w, _unit(product, data), rates)
        facts += f
        detail[product] = d
    return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, facts=facts,
                      source_ids=sorted({s for f in facts for s in f.source_ids}),
                      data={"windows": w, "products": detail})


def _windows(as_of):
    last = last_complete_month(as_of)
    recent = month_range(shift(last, -(TREND_WINDOW_MONTHS - 1)), last)
    return {"recent": recent, "year_ago": [shift(m, -12) for m in recent],
            "previous": [shift(m, -TREND_WINDOW_MONTHS) for m in recent],
            "last_12": month_range(shift(last, -11), last)}


def _window_facts(w):
    return [fact("recent_window", "Last 3 complete months", _label(w["recent"]), _label(w["recent"]), []),
            fact("year_ago_window", "Same 3 months one year earlier", _label(w["year_ago"]), _label(w["year_ago"]), []),
            fact("previous_window", "The 3 months before the recent window", _label(w["previous"]),
                 _label(w["previous"]), [])]


def _product(p, s, w, unit, rates):
    src_all = [f"usage:{i}" for i in s["usage_id"]]
    facts = [fact(f"{p}.months_of_history", f"{p}: months of usage data", len(s), f"{len(s)} months", src_all),
             fact(f"{p}.latest_month", f"{p}: latest month with data", s.index[-1], _label([s.index[-1]]), src_all)]
    unavailable = {}
    recent = _window_sum(s, w["recent"])
    if recent:
        facts.append(fact(f"{p}.recent_3m_units", f"{p}: units used in the last 3 complete months",
                          recent[0], f"{recent[0]:,.0f} {unit}", recent[1], unit))
    else:
        unavailable["recent_3m_units"] = _missing(s, w["recent"])
    if len(s) < MIN_MONTHS_FOR_TREND:
        unavailable["trend"] = f"short history ({len(s)} months); no trend reported"
    else:
        facts += _compare(p, s, recent, w["year_ago"], "yoy_3m_pct",
                          "change vs the same 3 months last year (seasonal comparison)", unavailable)
        facts += _compare(p, s, recent, w["previous"], "vs_prev_3m_pct",
                          "change vs the previous 3 months (not seasonally adjusted)", unavailable)
    facts += _seasonal(p, facts) + _utilisation(p, s, w) + _overage(p, s, w, rates, unavailable)
    return facts, {"unit": unit, "unavailable": unavailable,
                   "series": {m: {"units_used": _num(r.units_used), "included_units": _num(r.included_units),
                                  "usage_id": r.usage_id} for m, r in s.iterrows()}}


def _compare(p, s, recent, months, key, label, unavailable):
    base = _window_sum(s, months)
    if not recent or not base:
        unavailable[key] = _missing(s, months) if not base else "recent window incomplete"
        return []
    change = change_pct(recent[0], base[0])
    if change is None:
        unavailable[key] = "base period total is zero"
        return []
    return [fact(f"{p}.{key}", f"{p}: {label}", round(change, 1), pct_change(change), recent[1] + base[1], "%")]


def _utilisation(p, s, w):
    known = s.loc[[m for m in w["recent"] if m in s.index]].dropna(subset=["included_units"])
    out = []
    if not known.empty and known["included_units"].sum() > 0:
        util = known["units_used"].sum() / known["included_units"].sum() * 100
        out.append(fact(f"{p}.utilisation_recent_pct", f"{p}: used / included volume, last 3 complete months",
                        round(util, 1), pct(util), [f"usage:{i}" for i in known["usage_id"]], "%"))
    year = s.loc[[m for m in w["last_12"] if m in s.index]].dropna(subset=["included_units"])
    if not year.empty:
        over = int((year["units_used"] > year["included_units"]).sum())
        out.append(fact(f"{p}.months_over_included_12m", f"{p}: months above included volume (last 12 months)",
                        over, f"{over} of the last {len(year)} months", [f"usage:{i}" for i in year["usage_id"]],
                        "months"))
    return out


def _seasonal(p, facts):
    """Rule, not judgement: big move vs previous quarter but flat vs same quarter last year -> seasonal."""
    by_key = {f.key: f for f in facts}
    yoy, prev = by_key.get(f"{p}.yoy_3m_pct"), by_key.get(f"{p}.vs_prev_3m_pct")
    if not yoy or not prev or abs(prev.value) < SEASONAL_PREV_MIN_PCT or abs(yoy.value) >= SEASONAL_YOY_MAX_PCT:
        return []
    return [fact(f"{p}.seasonal_pattern", f"{p}: change vs previous 3 months looks seasonal (year-on-year is flat)",
                 True, "a seasonal swing: the same months last year show little change",
                 yoy.source_ids + prev.source_ids)]


def _overage_rates(client_id, product, data):
    """(start, end, rate, line_id) for every signed contract line of this product."""
    k = data.contracts[(data.contracts["client_id"] == client_id) & (data.contracts["status"] != "pending_signature")]
    lines = data.lines[data.lines["product_id"] == product].merge(k[["contract_id", "start_date", "end_date"]],
                                                                  on="contract_id")
    return [(r.start_date, r.end_date, r.overage_rate_eur_per_unit, r.line_id)
            for r in lines.itertuples() if pd.notna(r.overage_rate_eur_per_unit)]


def _overage(p, s, w, rates, unavailable):
    """Estimated overage charges in the last 12 months: excess units x the overage rate of the covering line."""
    year = s.loc[[m for m in w["last_12"] if m in s.index]].dropna(subset=["included_units"])
    over = year[year["units_used"] > year["included_units"]]
    if over.empty:
        return []
    total, lines = 0.0, set()
    for month, r in over.iterrows():
        rate = next(((x, lid) for start, end, x, lid in rates
                     if start <= pd.Timestamp(f"{month}-01") <= end), None)
        if rate is None:
            unavailable["overage_est_12m_eur"] = f"no overage rate found for {month}"
            return []
        total += (r["units_used"] - r["included_units"]) * rate[0]
        lines.add(rate[1])
    src = [f"usage:{i}" for i in over["usage_id"]] + [f"line:{l}" for l in sorted(lines)]
    return [fact(f"{p}.overage_est_12m_eur", f"{p}: estimated overage charges, last 12 months "
                 f"(units above included volume x contract overage rate)", round(total), eur(total), src, "EUR")]


def _window_sum(s, months):
    if any(m not in s.index or pd.isna(s.loc[m, "units_used"]) for m in months):
        return None
    rows = s.loc[months]
    return float(rows["units_used"].sum()), [f"usage:{i}" for i in rows["usage_id"]]


def _missing(s, months):
    gaps = [m for m in months if m not in s.index]
    return f"no data for {', '.join(gaps)}" if gaps else "incomplete window"


def _label(months):
    first, last = pd.Timestamp(f"{months[0]}-01"), pd.Timestamp(f"{months[-1]}-01")
    if len(months) == 1:
        return last.strftime("%b %Y")
    if first.year == last.year:
        return f"{first:%b}–{last:%b %Y}"
    return f"{first:%b %Y}–{last:%b %Y}"


def _unit(product, data):
    p = data.products[data.products["product_id"] == product]
    return p.iloc[0]["usage_unit"] if not p.empty and pd.notna(p.iloc[0]["usage_unit"]) else "units"


def _num(v):
    return None if pd.isna(v) else float(v)
