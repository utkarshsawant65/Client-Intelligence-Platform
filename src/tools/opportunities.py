"""Open CRM opportunities and those closed in the last 12 months."""
from datetime import date

import pandas as pd

from src.config import AS_OF
from src.db import Data
from src.models import ToolResult
from src.tools.common import day, eur, fact, ids

TOOL = "opportunities"
CLOSED_STAGES = {"Closed Won", "Closed Lost"}
GROWTH_TYPES = {"upsell", "cross_sell", "new_business"}
RECENT_DAYS = 365


def get_opportunities(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1) -> ToolResult:
    o = data.opps[data.opps["client_id"] == client_id].sort_values(["expected_close_date", "opp_id"])
    today = pd.Timestamp(as_of)
    open_ = o[~o["stage"].isin(CLOSED_STAGES)]
    recent = o[o["stage"].isin(CLOSED_STAGES) & (o["expected_close_date"] >= today - pd.Timedelta(days=RECENT_DAYS))]
    growth = open_[open_["opp_type"].isin(GROWTH_TYPES)]
    pipeline = growth["amount_eur"].dropna().sum()
    facts = [fact("open_opportunity_count", "Open CRM opportunities", len(open_), f"{len(open_)}",
                  ids("opp", open_["opp_id"])),
             fact("open_growth_pipeline_eur", "Expected annual value of open upsell/cross-sell/new business", pipeline,
                  eur(pipeline), ids("opp", growth["opp_id"]), "EUR")]
    for r in pd.concat([open_, recent]).itertuples():
        facts.append(fact(f"{r.opp_id}.summary", f"CRM opportunity {r.opp_id}", r.stage, _summary(r), [f"opp:{r.opp_id}"]))
    return ToolResult(tool=TOOL, call_id=f"{TOOL}#{call_n}", client_id=client_id, facts=facts,
                      source_ids=sorted({s for f in facts for s in f.source_ids}), none_found=o.empty,
                      note="No CRM opportunities found for this client." if o.empty else "",
                      data={"open": list(open_["opp_id"]), "recently_closed": list(recent["opp_id"])})


def _summary(r) -> str:
    what = r.opp_type.replace("_", "-") + (f" of {r.product_id}" if isinstance(r.product_id, str) else " (whole contract)")
    amount = f", {eur(r.amount_eur)}" if pd.notna(r.amount_eur) else ""
    close = f", expected close {day(r.expected_close_date)}" if pd.notna(r.expected_close_date) else ""
    step = f"; next step: {r.next_step}" if isinstance(r.next_step, str) else ""
    return f"{what}, {r.stage}{amount}{close}{step}"
