"""Small synthetic data builders for tool tests. Values are strings, as SQLite stores them."""
import pandas as pd

from src import db
from src.months import month_range

AS_OF = pd.Timestamp("2026-11-01").date()


def frame(table: str, rows: list[dict]) -> pd.DataFrame:
    cols = db.SPEC_BY_NAME[table].columns
    return pd.DataFrame([{c: r.get(c, "") for c in cols} for r in rows], columns=list(cols))


def usage_series(client, product, first, last, units="100", included="200", skip=(), start_id=1):
    rows = []
    for n, m in enumerate(month_range(first, last), start=start_id):
        if m not in skip:
            rows.append({"usage_id": f"U-{client}-{product}-{n:03d}", "client_id": client, "product_id": product,
                         "month": m, "units_used": units, "included_units": included, "source": "metering"})
    return rows


def contract(cid, client, start, end, status="active", arr="1000", notice="60", auto="Y", signed="2024-01-01"):
    return {"contract_id": cid, "client_id": client, "contract_type": "renewal", "start_date": start,
            "end_date": end, "term_months": "24", "auto_renew": auto, "notice_period_days": notice,
            "arr_eur": arr, "currency": "EUR", "status": status, "signed_date": signed}


def line(lid, cid, product, fee="1000", included="200"):
    return {"line_id": lid, "contract_id": cid, "product_id": product, "annual_fee_eur": fee,
            "included_units_monthly": included, "overage_rate_eur_per_unit": "1.0"}


def build(**tables) -> db.Data:
    """build(usage_monthly=[...], contracts=[...]) -> prepared Data."""
    return db.prepare({name: frame(name, rows) for name, rows in tables.items()})
