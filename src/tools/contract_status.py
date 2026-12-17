"""Contract and renewal position as of AS_OF.

In force = status 'active' AND start_date <= as_of <= end_date. 'pending_signature' is never in force.
Notice deadline = end_date - notice_period_days; days remaining are negative once it has passed.
"""
from datetime import date

import pandas as pd

from src.config import AS_OF
from src.db import Data
from src.models import ToolResult
from src.tools.common import change_pct, day, eur, eur_change, fact, ids, pct_change, rel_days

TOOL = "contract_status"
CLOSED_STAGES = {"Closed Won", "Closed Lost"}


def get_contract_status(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1) -> ToolResult:
    today = pd.Timestamp(as_of)
    k = data.contracts[data.contracts["client_id"] == client_id].sort_values("start_date")
    current = _in_force(k, today)
    facts = [fact("contract_in_force", "Is a signed contract in force today?", current is not None,
                  "yes" if current is not None else "no", ids("contracts", k["contract_id"]))]
    if current is not None:
        facts += _current_facts(current, data, today) + _last_renewal_facts(current, k)
    else:
        facts += _last_ended_facts(k, today)
    reference = current if current is not None else _last_signed(k, today)
    facts += _pending_facts(k, reference) + _crm_renewal_facts(client_id, data, reference)
    return ToolResult(tool=TOOL, call_id=f"{TOOL}#{call_n}", client_id=client_id, facts=facts,
                      source_ids=sorted({s for f in facts for s in f.source_ids}), none_found=k.empty,
                      note="No contracts found for this client." if k.empty else "")


def _in_force(k, today):
    rows = k[(k["status"] == "active") & (k["start_date"] <= today) & (k["end_date"] >= today)]
    return None if rows.empty else rows.iloc[-1]


def _last_signed(k, today):
    rows = k[(k["status"] != "pending_signature") & (k["start_date"] <= today)]
    return None if rows.empty else rows.sort_values("end_date").iloc[-1]


def _current_facts(cur, data, today):
    src = [f"contracts:{cur['contract_id']}"]
    lines = data.lines[data.lines["contract_id"] == cur["contract_id"]].sort_values("product_id")
    deadline = cur["end_date"] - pd.Timedelta(days=int(cur["notice_period_days"]))
    to_end, to_notice = (cur["end_date"] - today).days, (deadline - today).days
    auto = cur["auto_renew"] == "Y"
    return [
        fact("contract_id", "Contract in force", cur["contract_id"], cur["contract_id"], src),
        fact("arr_eur", "Current ARR", cur["arr_eur"], eur(cur["arr_eur"]), src, "EUR"),
        fact("start_date", "Contract start", day(cur["start_date"]), day(cur["start_date"]), src),
        fact("end_date", "Contract end", day(cur["end_date"]), day(cur["end_date"]), src),
        fact("days_to_end", "Days until contract end", to_end, rel_days(to_end), src, "days"),
        fact("notice_period_days", "Notice period", int(cur["notice_period_days"]),
             f"{int(cur['notice_period_days'])} days", src, "days"),
        fact("notice_deadline", "Notice deadline (end minus notice period)", day(deadline), day(deadline), src),
        fact("days_to_notice_deadline", "Days until notice deadline (negative = passed)", to_notice,
             rel_days(to_notice), src, "days"),
        fact("auto_renew", "Auto-renews?", auto, "auto-renews for the same term unless notice is given" if auto
             else "does not auto-renew; it ends unless a renewal is signed", src),
        fact("products", "Products on the contract", list(lines["product_id"]),
             _product_names(lines["product_id"], data), src + ids("line", lines["line_id"])),
    ]


def _last_renewal_facts(cur, k):
    prev = k[(k["end_date"] < cur["start_date"]) & (k["status"] != "pending_signature")]
    if prev.empty or cur["contract_type"] != "renewal":
        return []
    prev = prev.sort_values("end_date").iloc[-1]
    src = [f"contracts:{prev['contract_id']}", f"contracts:{cur['contract_id']}"]
    diff, change = cur["arr_eur"] - prev["arr_eur"], change_pct(cur["arr_eur"], prev["arr_eur"])
    out = [fact("previous_arr_eur", "ARR of the previous contract", prev["arr_eur"], eur(prev["arr_eur"]), src,
                "EUR"),
           fact("arr_change_at_last_renewal_eur", "ARR change at last renewal", diff, eur_change(diff), src, "EUR")]
    if change is not None:
        out.append(fact("arr_change_at_last_renewal_pct", "ARR change at last renewal (%)", round(change, 1),
                        pct_change(change), src, "%"))
    return out


def _last_ended_facts(k, today):
    ended = k[(k["status"] != "pending_signature") & (k["end_date"] < today)]
    if ended.empty:
        return []
    last = ended.sort_values("end_date").iloc[-1]
    src, since = [f"contracts:{last['contract_id']}"], (today - last["end_date"]).days
    return [fact("last_contract_id", "Most recent contract (ended)", last["contract_id"], last["contract_id"], src),
            fact("last_contract_end_date", "Most recent contract ended on", day(last["end_date"]),
                 day(last["end_date"]), src),
            fact("days_since_last_contract_end", "Days since the last contract ended", since, f"{since} days", src,
                 "days"),
            fact("last_contract_arr_eur", "ARR of the most recent contract", last["arr_eur"], eur(last["arr_eur"]),
                 src, "EUR"),
            fact("last_contract_auto_renew", "Did the most recent contract auto-renew?", last["auto_renew"] == "Y",
                 "it was set to auto-renew unless notice was given" if last["auto_renew"] == "Y"
                 else "it did not auto-renew; it ended on its end date", src),
            fact("last_contract_notice_period_days", "Notice period of the most recent contract",
                 int(last["notice_period_days"]), f"{int(last['notice_period_days'])} days", src, "days")]


def _pending_facts(k, reference):
    pending = k[k["status"] == "pending_signature"]
    if pending.empty:
        return []
    p = pending.sort_values("start_date").iloc[-1]
    src = [f"contracts:{p['contract_id']}"]
    out = [fact("pending_contract_id", "Contract drafted but not signed (not in force)", p["contract_id"],
                p["contract_id"], src),
           fact("pending_start_date", "Pending contract start", day(p["start_date"]), day(p["start_date"]), src),
           fact("pending_arr_eur", "ARR of the pending contract", p["arr_eur"], eur(p["arr_eur"]), src, "EUR")]
    change = None if reference is None else change_pct(p["arr_eur"], reference["arr_eur"])
    if change is not None:
        out.append(fact("pending_vs_reference_arr_pct", "Pending ARR vs current/last signed ARR (%)", round(change, 1),
                        pct_change(change), src + [f"contracts:{reference['contract_id']}"], "%"))
    return out


def _crm_renewal_facts(client_id, data, reference):
    o = data.opps
    opps = o[(o["client_id"] == client_id) & (o["opp_type"] == "renewal") & ~o["stage"].isin(CLOSED_STAGES)]
    if opps.empty:
        return []
    opp = opps.sort_values("created_date").iloc[-1]
    src = [f"opp:{opp['opp_id']}"]
    out = [fact("crm_renewal_amount_eur", "Proposed renewal ARR in CRM", opp["amount_eur"], eur(opp["amount_eur"]),
                src, "EUR"),
           fact("crm_renewal_stage", "CRM renewal stage", opp["stage"], opp["stage"], src),
           fact("crm_renewal_expected_close", "CRM renewal expected close", day(opp["expected_close_date"]),
                day(opp["expected_close_date"]), src)]
    if reference is not None and change_pct(opp["amount_eur"], reference["arr_eur"]) is not None:
        both = src + [f"contracts:{reference['contract_id']}"]
        diff = opp["amount_eur"] - reference["arr_eur"]
        out += [fact("crm_renewal_vs_arr_eur", "CRM renewal amount minus current/last ARR", diff, eur_change(diff),
                     both, "EUR"),
                fact("crm_renewal_vs_arr_pct", "CRM renewal amount vs current/last ARR (%)",
                     round(change_pct(opp["amount_eur"], reference["arr_eur"]), 1),
                     pct_change(change_pct(opp["amount_eur"], reference["arr_eur"])), both, "%")]
    return out


def _product_names(product_ids, data) -> str:
    names = dict(zip(data.products["product_id"], data.products["product_name"]))
    return ", ".join(f"{names[p]} ({p})" if p in names else p for p in product_ids) or "none"
