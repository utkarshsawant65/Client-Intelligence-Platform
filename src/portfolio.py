"""Portfolio view: one row per client with a transparent, rule-based posture, ranked by urgency.

Posture is a triage aid for reps, not a churn prediction: the thresholds are explicit and have not been validated
against real churn outcomes. Usage is checked first because it is the strongest risk signal; risk outranks growth.
"""
from datetime import date

from src.config import AS_OF, OUTPUTS_DIR
from src.db import Data
from src.quality import check_data_quality
from src.tools.contract_status import get_contract_status
from src.tools.support_summary import get_support_summary
from src.tools.usage_trend import get_usage_trend
from src.tools.whitespace import get_whitespace

DECLINE_YOY_PCT, GROWTH_YOY_PCT = -15.0, 15.0
LOW_CSAT, CRM_CUT_PCT, NOTICE_WINDOW_DAYS = 3.0, -10.0, 90
ORDER = ["At risk", "Renewal window", "Expansion signal", "Steady"]


def posture(s: dict) -> tuple[str, list[str]]:
    risk = []
    if not s["in_force"]:
        risk.append("no signed contract in force")
    if s["declining"]:
        risk.append("usage down vs same months last year: " + ", ".join(s["declining"]))
    if s["avg_csat"] is not None and s["avg_csat"] < LOW_CSAT:
        risk.append("low recent CSAT")
    if s["crm_vs_arr_pct"] is not None and s["crm_vs_arr_pct"] <= CRM_CUT_PCT:
        risk.append("CRM renewal amount well below current ARR")
    if risk:
        return "At risk", risk
    if s["days_to_notice"] is not None and s["days_to_notice"] <= NOTICE_WINDOW_DAYS:
        return "Renewal window", ["notice deadline passed" if s["days_to_notice"] < 0 else "notice deadline soon"]
    growth = ([f"running above included volume: {', '.join(s['volume_upsell'])}"] if s["volume_upsell"] else []) + \
             ([f"strong-fit products not held: {', '.join(s['strong_fit'])}"] if s["strong_fit"] else []) + \
             ([f"usage growing: {', '.join(s['growing'])}"] if s["growing"] else [])
    return ("Expansion signal", growth) if growth else ("Steady", [])


def signals(client_id: str, data: Data, as_of: date = AS_OF) -> dict:
    k = {f.key: f for f in get_contract_status(client_id, data, as_of).facts}
    u = {f.key: f for f in get_usage_trend(client_id, data, as_of).facts}
    s = {f.key: f for f in get_support_summary(client_id, data, as_of).facts}
    w = get_whitespace(client_id, data, as_of).data
    yoy = {key.split(".")[0]: f.value for key, f in u.items() if key.endswith(".yoy_3m_pct")}
    seasonal = {key.split(".")[0] for key in u if key.endswith(".seasonal_pattern")}
    value = lambda d, key: d[key].value if key in d else None
    return {
        "in_force": value(k, "contract_in_force"),
        "arr_eur": value(k, "arr_eur") or value(k, "last_contract_arr_eur"),
        "days_to_notice": value(k, "days_to_notice_deadline"),
        "crm_vs_arr_pct": value(k, "crm_renewal_vs_arr_pct"),
        "declining": sorted(p for p, v in yoy.items() if v <= DECLINE_YOY_PCT and p not in seasonal),
        "growing": sorted(p for p, v in yoy.items() if v >= GROWTH_YOY_PCT),
        "avg_csat": value(s, "avg_csat"),
        "open_tickets": value(s, "open_tickets"),
        "volume_upsell": w.get("volume_upsell", []),
        "strong_fit": [p for p, f in w.get("fit", {}).items() if f["tier"] == "strong"],
        "data_issues": len(check_data_quality(client_id, data, as_of).issues),
    }


def build_portfolio(data: Data, as_of: date = AS_OF) -> list[dict]:
    rows = []
    for c in data.clients.sort_values("client_id").itertuples():
        s = signals(c.client_id, data, as_of)
        label, reasons = posture(s)
        rows.append({"client_id": c.client_id, "client_name": c.client_name, "segment": c.segment,
                     "owner": c.account_owner, "posture": label, "reasons": reasons, **s})
    return sorted(rows, key=lambda r: (ORDER.index(r["posture"]), -(r["arr_eur"] or 0)))


def write_portfolio(data: Data, as_of: date = AS_OF):
    rows = build_portfolio(data, as_of)
    lines = [f"# Portfolio view (as of {as_of:%Y-%m-%d})", "",
             "Rule-based triage, not a churn prediction. Rules: `src/portfolio.py`. Risk outranks growth.", "",
             "| Posture | Client | Segment | Owner | ARR | Notice deadline (days) | CSAT | Open tickets | "
             "Data issues | Why |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        arr = f"€{r['arr_eur']:,.0f}" if r["arr_eur"] else "—"
        csat = f"{r['avg_csat']:.1f}" if r["avg_csat"] is not None else "—"
        notice = r["days_to_notice"] if r["days_to_notice"] is not None else "—"
        lines.append(f"| {r['posture']} | {r['client_name']} ({r['client_id']}) | {r['segment']} | {r['owner']} | "
                     f"{arr} | {notice} | {csat} | {r['open_tickets']} | {r['data_issues']} | "
                     f"{'; '.join(r['reasons']) or '—'} |")
    path = OUTPUTS_DIR / "portfolio.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path, rows
