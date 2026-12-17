"""Per-client data quality checks. Emits DataIssue objects; confidence per section is computed from them.

Never fixes data silently and never uses the LLM. Missing months are unknown, not zero (invariant 5).
"""
from datetime import date

import pandas as pd

from src.config import AS_OF, MIN_MONTHS_FOR_TREND
from src.db import Data
from src.models import DataIssue, ToolResult
from src.months import last_complete_month, month_range

SECTIONS = ("profile", "contract", "usage", "support", "whitespace", "opportunities", "relationship")
CLOSED_STAGES = {"Closed Won", "Closed Lost"}
LOW_CONFIDENCE_KINDS = {"short_history", "no_usage_data"}


def check_data_quality(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1) -> ToolResult:
    issues = list(data.issues_for(client_id))  # duplicates / unparseable values found by the loader
    for check in (_usage_checks, _contract_checks, _ticket_checks, _opportunity_checks, _profile_checks):
        issues += check(client_id, data, as_of)
    for issue in issues:
        issue.client_id = client_id
    return ToolResult(tool="data_quality", call_id=f"data_quality#{call_n}", client_id=client_id, issues=issues,
                      source_ids=sorted({s for i in issues for s in i.source_ids}),
                      data={"confidence": confidence_by_section(issues)},
                      note="" if issues else "No data quality issues found for this client.")


def confidence_by_section(issues: list[DataIssue]) -> dict[str, str]:
    """high: no material issues; medium: a medium issue; low: a high issue or too little history."""
    out = {}
    for section in SECTIONS:
        hits = [i for i in issues if section in i.sections]
        if any(i.severity == "high" or i.kind in LOW_CONFIDENCE_KINDS for i in hits):
            out[section] = "low"
        elif any(i.severity == "medium" for i in hits):
            out[section] = "medium"
        else:
            out[section] = "high"
    return out


def _issue(kind, severity, message, table, source_ids, sections) -> DataIssue:
    return DataIssue(kind=kind, severity=severity, message=message, table=table,
                     source_ids=source_ids, sections=sections)


# --- usage --------------------------------------------------------------------------
def _usage_checks(client_id, data, as_of):
    usage = data.usage[data.usage["client_id"] == client_id]
    if usage.empty:
        return [_issue("no_usage_data", "medium", "No usage data was received for this client.",
                       "usage_monthly", [], ["usage"])]
    issues = []
    last = last_complete_month(as_of)
    for product, series in usage.groupby("product_id", sort=True):
        issues += _series_checks(product, series, last)
    return issues


def _series_checks(product, series, last_month):
    months = sorted(series["month"])
    ids = [f"usage:{i}" for i in series.sort_values("month")["usage_id"]]
    issues = []
    missing = [m for m in month_range(months[0], last_month) if m not in set(months)]
    if missing:
        issues.append(_issue("missing_month", "medium",
                             f"{product}: no usage data received for {', '.join(missing)}. "
                             f"Treated as unknown, not zero.", "usage_monthly", ids, ["usage"]))
    if len(months) < MIN_MONTHS_FOR_TREND:
        issues.append(_issue("short_history", "medium",
                             f"{product}: only {len(months)} month(s) of usage ({months[0]} to {months[-1]}); "
                             f"too short for a trend.", "usage_monthly", ids, ["usage"]))
    uncovered = series[series["included_units"].isna()].sort_values("month")
    if not uncovered.empty:
        issues.append(_issue("no_contract_coverage", "medium",
                             f"{product}: no signed contract covered {', '.join(uncovered['month'])}; "
                             f"included volume and utilisation are unknown for those months.", "usage_monthly",
                             [f"usage:{i}" for i in uncovered["usage_id"]], ["usage", "contract"]))
    return issues


# --- contracts ------------------------------------------------------------------------
def _contract_checks(client_id, data, as_of):
    contracts = data.contracts[data.contracts["client_id"] == client_id]
    issues = []
    for _, k in contracts.iterrows():
        issues += _status_vs_dates(k, pd.Timestamp(as_of))
        issues += _arr_vs_lines(k, data.lines[data.lines["contract_id"] == k["contract_id"]])
    return issues


def _status_vs_dates(k, as_of):
    running = k["start_date"] <= as_of <= k["end_date"]
    ended = k["end_date"] < as_of
    bad = (k["status"] == "active" and not running) or (k["status"] == "expired" and not ended)
    if not bad:
        return []
    return [_issue("status_date_conflict", "high",
                   f"Contract {k['contract_id']} has status '{k['status']}' but its dates "
                   f"({k['start_date']:%Y-%m-%d} to {k['end_date']:%Y-%m-%d}) say otherwise.",
                   "contracts", [f"contracts:{k['contract_id']}"], ["contract"])]


def _arr_vs_lines(k, lines):
    if lines.empty or pd.isna(k["arr_eur"]) or lines["annual_fee_eur"].sum() == k["arr_eur"]:
        return []
    return [_issue("arr_mismatch", "medium",
                   f"Contract {k['contract_id']}: ARR does not equal the sum of its line fees.", "contracts",
                   [f"contracts:{k['contract_id']}"] + [f"line:{i}" for i in lines["line_id"]], ["contract"])]


# --- tickets, CRM, profile --------------------------------------------------------------
def _ticket_checks(client_id, data, as_of):
    t = data.tickets[data.tickets["client_id"] == client_id]
    bad = t[((t["status"] == "closed") & t["closed_date"].isna()) | ((t["status"] == "open") & t["closed_date"].notna())]
    return [_issue("status_date_conflict", "low", f"Ticket {r.ticket_id}: status '{r.status}' does not match its "
                   f"closed date.", "support_tickets", [f"ticket:{r.ticket_id}"], ["support"])
            for r in bad.itertuples()]


def _opportunity_checks(client_id, data, as_of):
    o = data.opps[data.opps["client_id"] == client_id]
    stale = o[~o["stage"].isin(CLOSED_STAGES) & (o["expected_close_date"] < pd.Timestamp(as_of))]
    return [_issue("stale_crm_opportunity", "medium",
                   f"CRM opportunity {r.opp_id} ({r.opp_type}) is still '{r.stage}' although its expected close "
                   f"date {r.expected_close_date:%Y-%m-%d} has passed; the CRM may be out of date.",
                   "crm_opportunities", [f"opp:{r.opp_id}"], ["opportunities", "contract"])
            for r in stale.itertuples()]


def _profile_checks(client_id, data, as_of):
    c = data.clients[data.clients["client_id"] == client_id]
    k = data.contracts[data.contracts["client_id"] == client_id]
    if c.empty or k.empty or pd.isna(c.iloc[0]["customer_since"]):
        return []
    first = k["start_date"].min()
    if c.iloc[0]["customer_since"] <= first:
        return []
    return [_issue("customer_since_conflict", "low", "customer_since is later than the client's first contract "
                   "start.", "clients", [f"client:{client_id}"], ["profile"])]
