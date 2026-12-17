"""Client profile: segment, country, owner, tier, customer since."""
from datetime import date

import pandas as pd

from src.config import AS_OF
from src.db import Data
from src.models import ToolResult
from src.tools.common import day, fact

TOOL = "client_profile"
FIELDS = (("client_name", "Client name"), ("segment", "Segment"), ("country", "Country"),
          ("account_owner", "Account owner"), ("tier", "Tier"))


def get_client_profile(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1) -> ToolResult:
    c = data.clients[data.clients["client_id"] == client_id]
    call_id = f"{TOOL}#{call_n}"
    if c.empty:
        return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, none_found=True,
                          note="Client not found.")
    row, src = c.iloc[0], [f"client:{client_id}"]
    facts = [fact(k, label, row[k], row[k], src) for k, label in FIELDS if pd.notna(row[k])]
    if pd.notna(row["customer_since"]):
        since = row["customer_since"]
        years = int((pd.Timestamp(as_of) - since).days // 365.25)
        facts += [fact("customer_since", "Customer since", day(since), day(since), src),
                  fact("tenure_years", "Years as a customer", years, f"{years} years", src, "years")]
    return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, facts=facts, source_ids=src)
