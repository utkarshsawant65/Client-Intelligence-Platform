"""White-space: products the client does not hold, with evidence for why they might fit.

Held = products on the contract in force (or the latest signed contract if none is in force).
Candidates must fit the client's segment (products.typical_segments) and have their prerequisite
("Requires the <product name>." in products.description) held. Excluded products are listed with the reason.
Signals: segment peer adoption, often_bought_with links, open/lost CRM opportunities, tickets about the product.
"""
import re
from datetime import date

import pandas as pd

from src.config import AS_OF
from src.db import Data
from src.models import ToolResult
from src.tools.common import day, eur, fact, ids

TOOL = "whitespace"
CLOSED_STAGES = {"Closed Won", "Closed Lost"}
RECENT_LOSS_DAYS = 365
REQUIRES = re.compile(r"Requires (?:the )?([^.]+)\.", re.IGNORECASE)

# Transparent, rule-based fit score (a ranking aid, not a prediction; weights are not validated on outcomes).
FIT_RULES = {"segment fit": 3, "most segment peers hold it": 2, "some segment peers hold it": 1,
             "often bought with a held product": 2, "open CRM opportunity": 3,
             "client raised tickets about it": 3, "lost in the last 12 months": -2}
STRONG_FIT, MODERATE_FIT = 8, 5
# Volume upsell on held products: running hot and not in decline.
HOT_UTILISATION_PCT, HOT_MONTHS_OVER, DECLINE_YOY_PCT = 90.0, 3, -10.0


def get_whitespace(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1) -> ToolResult:
    call_id = f"{TOOL}#{call_n}"
    client = data.clients[data.clients["client_id"] == client_id]
    if client.empty or data.products.empty:
        return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, none_found=True,
                          note="Client or product catalogue not found; no white-space analysis.")
    today, segment = pd.Timestamp(as_of), client.iloc[0]["segment"]
    held, held_src = held_products(client_id, data, today)
    peers = data.clients[(data.clients["segment"] == segment) & (data.clients["client_id"] != client_id)]
    holdings = {cid: held_products(cid, data, today) for cid in peers["client_id"]}
    facts, scored, excluded, fit = [], [], {}, {}
    for p in data.products.sort_values("product_id").itertuples():
        if p.product_id in held:
            continue
        reason = _exclusion(p, segment, held, data)
        if reason:
            excluded[p.product_id] = reason
            continue
        product_facts = _signals(p, client_id, segment, held, held_src, holdings, data, today)
        fit[p.product_id] = _fit_score(p.product_id, product_facts, len(holdings))
        product_facts.append(fact(f"{p.product_id}.fit_score", f"{p.product_id}: rule-based fit score "
                                  f"({'; '.join(fit[p.product_id]['signals'])})", fit[p.product_id]["points"],
                                  f"{fit[p.product_id]['tier']} fit", sorted({s for f in product_facts for s in f.source_ids})))
        scored.append((fit[p.product_id]["points"], p.product_id, product_facts))
    scored.sort(key=lambda x: (-x[0], x[1]))
    candidates = [pid for _, pid, _ in scored]
    for _, _, product_facts in scored:
        facts += product_facts
    volume, facts_volume = _volume_upsell(client_id, held, data, as_of)
    facts += facts_volume
    facts.insert(0, fact("held_products", "Products the client holds", sorted(held), ", ".join(sorted(held)) or "none",
                         held_src))
    facts.insert(1, fact("candidate_count", "Products not held that fit the segment", len(candidates),
                         f"{len(candidates)}", [f"client:{client_id}"]))
    return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, facts=facts,
                      source_ids=sorted({s for f in facts for s in f.source_ids}),
                      data={"segment": segment, "candidates": candidates, "excluded": excluded, "fit": fit,
                            "volume_upsell": volume, "scoring": FIT_RULES},
                      note="" if candidates else "No products outside the current contract fit this client's segment.")


def held_products(client_id, data, today) -> tuple[set[str], list[str]]:
    k = data.contracts[(data.contracts["client_id"] == client_id) & (data.contracts["status"] != "pending_signature")
                       & (data.contracts["start_date"] <= today)]
    if k.empty:
        return set(), []
    in_force = k[(k["status"] == "active") & (k["end_date"] >= today)]
    chosen = (in_force if not in_force.empty else k).sort_values("start_date").iloc[-1]
    lines = data.lines[data.lines["contract_id"] == chosen["contract_id"]]
    return set(lines["product_id"]), [f"contracts:{chosen['contract_id']}"] + ids("line", lines["line_id"])


def _exclusion(p, segment, held, data) -> str:
    if segment not in _split(p.typical_segments):
        return f"not typically sold to the {segment} segment"
    prereq = _prerequisite(p, data)
    if prereq and prereq not in held:
        return f"requires {prereq}, which the client does not hold"
    return ""


def _prerequisite(p, data) -> str | None:
    m = REQUIRES.search(p.description if isinstance(p.description, str) else "")
    if not m:
        return None
    names = {n.casefold(): pid for pid, n in zip(data.products["product_id"], data.products["product_name"])}
    return names.get(m.group(1).strip().casefold())


def _signals(p, client_id, segment, held, held_src, holdings, data, today):
    pid, src = p.product_id, [f"product:{p.product_id}"]
    adopters = [cid for cid, (prods, _) in holdings.items() if pid in prods]
    peer_src = [s for cid in adopters for s in holdings[cid][1][:1]]
    out = [fact(f"{pid}.fit", f"{pid}: why it fits", f"sold to {segment}", f"typically sold to the {segment} segment",
                src + [f"client:{client_id}"]),
           fact(f"{pid}.peer_adoption", f"{pid}: segment peers holding it", len(adopters),
                f"{len(adopters)} of {len(holdings)} {segment} peers", src + peer_src)]
    if pd.notna(p.list_price_from_eur):
        out.append(fact(f"{pid}.list_price_from_eur", f"{pid}: list price from (per year)", p.list_price_from_eur,
                        eur(p.list_price_from_eur), src, "EUR"))
    out += _related(p, held, held_src, data) + _crm(pid, client_id, data, today) + _tickets(pid, client_id, data)
    return out


def _related(p, held, held_src, data):
    names = dict(zip(data.products["product_id"], data.products["product_name"]))
    links = {h for h in held if p.product_id in _split(_obw(h, data))} | (set(_split(p.often_bought_with)) & held)
    if not links:
        return []
    text = "often bought with " + ", ".join(names.get(h, h) for h in sorted(links))
    return [fact(f"{p.product_id}.related_to_held", f"{p.product_id}: linked to products held", sorted(links), text,
                 [f"product:{p.product_id}"] + [f"product:{h}" for h in sorted(links)] + held_src[:1])]


def _crm(pid, client_id, data, today):
    o = data.opps[(data.opps["client_id"] == client_id) & (data.opps["product_id"] == pid)]
    out = []
    for r in o[~o["stage"].isin(CLOSED_STAGES)].itertuples():
        amount = f", {eur(r.amount_eur)}" if pd.notna(r.amount_eur) else ""
        out.append(fact(f"{pid}.open_opportunity", f"{pid}: open CRM opportunity", r.opp_id,
                        f"{r.opp_id} ({r.opp_type}, {r.stage}{amount})", [f"opp:{r.opp_id}"]))
    lost = o[(o["stage"] == "Closed Lost") & (o["expected_close_date"] >= today - pd.Timedelta(days=RECENT_LOSS_DAYS))]
    for r in lost.itertuples():
        out.append(fact(f"{pid}.recently_lost", f"{pid}: lost in the last 12 months - do not re-pitch without saying so",
                        r.opp_id, f"{r.opp_id} lost {day(r.expected_close_date)} ({r.next_step})", [f"opp:{r.opp_id}"]))
    return out


def _tickets(pid, client_id, data):
    t = data.tickets[(data.tickets["client_id"] == client_id) & (data.tickets["product_id"] == pid)]
    if t.empty:
        return []
    text = "; ".join(f"{r.ticket_id} ({r.category}: {r.subject})" for r in t.sort_values("opened_date").itertuples())
    return [fact(f"{pid}.interest_tickets", f"{pid}: client raised tickets about this product (interest signal)",
                 list(t["ticket_id"]), text, ids("ticket", t["ticket_id"]))]


def _fit_score(pid, product_facts, peers_total):
    keys = {f.key.split(".", 1)[1]: f for f in product_facts}
    signals = ["segment fit"]
    adopters = keys["peer_adoption"].value
    if peers_total and adopters / peers_total >= 0.5:
        signals.append("most segment peers hold it")
    elif adopters:
        signals.append("some segment peers hold it")
    for key, label in (("related_to_held", "often bought with a held product"),
                       ("open_opportunity", "open CRM opportunity"),
                       ("interest_tickets", "client raised tickets about it"),
                       ("recently_lost", "lost in the last 12 months")):
        if key in keys:
            signals.append(label)
    points = sum(FIT_RULES[s] for s in signals)
    tier = "strong" if points >= STRONG_FIT else "moderate" if points >= MODERATE_FIT else "low"
    return {"points": points, "tier": tier, "signals": signals}


def _volume_upsell(client_id, held, data, as_of):
    """Held products running hot (high utilisation or repeated overage) and not declining year on year."""
    from src.tools.usage_trend import get_usage_trend
    u = {f.key: f for f in get_usage_trend(client_id, data, as_of).facts}
    out, facts = [], []
    for p in sorted(held):
        util, over, yoy = u.get(f"{p}.utilisation_recent_pct"), u.get(f"{p}.months_over_included_12m"), \
            u.get(f"{p}.yoy_3m_pct")
        hot = (util and util.value >= HOT_UTILISATION_PCT) or (over and over.value >= HOT_MONTHS_OVER)
        if not hot or (yoy and yoy.value <= DECLINE_YOY_PCT):
            continue
        parts = ([f"{util.display} of included volume used in the last 3 months"] if util else []) + \
                ([f"above the allowance in {over.display}"] if over and over.value else [])
        cost = u.get(f"{p}.overage_est_12m_eur")
        if cost:
            parts.append(f"estimated overage {cost.display} in the last 12 months")
        src = sorted({s for f in (util, over, cost) if f for s in f.source_ids})
        out.append(p)
        facts.append(fact(f"{p}.volume_upsell", f"{p}: held product running above or near its included volume "
                          f"(candidate for a larger allowance)", True, "; ".join(parts), src))
    return out, facts


def _obw(product_id, data):
    row = data.products[data.products["product_id"] == product_id]
    return row.iloc[0]["often_bought_with"] if not row.empty else ""


def _split(value) -> list[str]:
    return [v.strip() for v in value.split(";") if v.strip()] if isinstance(value, str) else []
