"""Support health in a window before AS_OF, compared with the window before it.

CSAT: blanks ignored; the number answered is always reported. Tickets are assigned to a window by opened_date.
"""
from datetime import date

import pandas as pd

from src.config import AS_OF, SUPPORT_WINDOW_DAYS
from src.db import Data
from src.models import ToolResult
from src.tools.common import change_pct, day, fact, ids, pct_change

TOOL = "support_summary"
NOTABLE_PRIORITIES = {"P1", "P2"}


def get_support_summary(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1,
                        window_days: int = SUPPORT_WINDOW_DAYS) -> ToolResult:
    t = data.tickets[data.tickets["client_id"] == client_id]
    today = pd.Timestamp(as_of)
    start, prev_start = today - pd.Timedelta(days=window_days), today - pd.Timedelta(days=2 * window_days)
    cur = t[(t["opened_date"] >= start) & (t["opened_date"] < today)]
    prev = t[(t["opened_date"] >= prev_start) & (t["opened_date"] < start)]
    span = f"{day(start)} to {day(today - pd.Timedelta(days=1))}"
    facts = [fact("window", "Support window", span, span, [])]
    facts += _volume(cur, prev) + _breakdown(cur) + _open(t, today) + _csat(cur, prev) + _notable(cur)
    return ToolResult(tool=TOOL, call_id=f"{TOOL}#{call_n}", client_id=client_id, facts=facts,
                      source_ids=sorted({s for f in facts for s in f.source_ids}), none_found=t.empty,
                      note="No support tickets found for this client." if t.empty else "",
                      data={"window_days": window_days, "tickets_in_window": cur["ticket_id"].tolist()})


def _volume(cur, prev):
    out = [fact("tickets_in_window", "Tickets opened in the window", len(cur), f"{len(cur)}",
                ids("ticket", cur["ticket_id"]), "tickets"),
           fact("tickets_prev_window", "Tickets opened in the previous window", len(prev), f"{len(prev)}",
                ids("ticket", prev["ticket_id"]), "tickets")]
    change = change_pct(len(cur), len(prev))
    if change is not None:
        out.append(fact("tickets_change_pct", "Change in ticket volume vs previous window", round(change, 1),
                        pct_change(change), ids("ticket", list(cur["ticket_id"]) + list(prev["ticket_id"])), "%"))
    return out


def _breakdown(cur):
    out = []
    for col in ("priority", "category"):
        for value, grp in sorted(cur.groupby(col), key=lambda kv: kv[0]):
            out.append(fact(f"{col}.{value}", f"Tickets in window with {col} {value}", len(grp), f"{len(grp)}",
                            ids("ticket", grp["ticket_id"]), "tickets"))
    return out


def _open(t, today):
    o = t[t["status"] == "open"].sort_values("opened_date")
    out = [fact("open_tickets", "Tickets currently open", len(o), f"{len(o)}", ids("ticket", o["ticket_id"]),
                "tickets")]
    if not o.empty:
        age = (today - o.iloc[0]["opened_date"]).days
        out.append(fact("oldest_open_ticket_age_days", "Age of the oldest open ticket", age, f"{age} days",
                        [f"ticket:{o.iloc[0]['ticket_id']}"], "days"))
    return out


def _csat(cur, prev):
    closed = cur[cur["status"] == "closed"]
    answered = closed.dropna(subset=["csat_score"])
    out = [fact("csat_answered", "Closed tickets in window with a CSAT answer", len(answered),
                f"{len(answered)} of {len(closed)} closed tickets", ids("ticket", closed["ticket_id"]))]
    if not answered.empty:
        avg = float(answered["csat_score"].mean())
        out.append(fact("avg_csat", "Average CSAT in window (1-5, blanks ignored)", round(avg, 1), f"{avg:.1f} / 5",
                        ids("ticket", answered["ticket_id"])))
    prev_answered = prev[prev["status"] == "closed"].dropna(subset=["csat_score"])
    if not prev_answered.empty:
        avg = float(prev_answered["csat_score"].mean())
        out.append(fact("avg_csat_prev_window", "Average CSAT in previous window", round(avg, 1), f"{avg:.1f} / 5",
                        ids("ticket", prev_answered["ticket_id"])))
    return out


def _notable(cur):
    n = cur[cur["priority"].isin(NOTABLE_PRIORITIES)].sort_values("opened_date")
    if n.empty:
        return []
    text = "; ".join(f"{r.ticket_id} ({r.priority} {r.category}, opened {day(r.opened_date)}, {r.status}: "
                     f"{r.subject})" for r in n.itertuples())
    return [fact("notable_tickets", "High-priority (P1/P2) tickets in window", list(n["ticket_id"]), text,
                 ids("ticket", n["ticket_id"]))]
