"""Load the source data (SQLite stores TEXT), cast types, and remove duplicates. Every fix is logged as a DataIssue.

Rules: '' -> missing (never zero); duplicates are found by business key, not only primary key; rows are sorted by
primary key first so the result does not depend on row order. Source data is never modified.
"""
import sqlite3
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import pandas as pd

from src.config import DB_PATH
from src.models import DataIssue


@dataclass(frozen=True)
class TableSpec:
    name: str                       # SQLite table
    attr: str                       # attribute on Data
    prefix: str                     # citation prefix, e.g. "usage" -> [usage:U-00422]
    pk: str
    columns: tuple[str, ...]
    ints: tuple[str, ...] = ()
    floats: tuple[str, ...] = ()
    dates: tuple[str, ...] = ()
    business_key: tuple[str, ...] = ()
    section: str = ""


SPECS = (
    TableSpec("clients", "clients", "client", "client_id",
              ("client_id", "client_name", "segment", "country", "account_owner", "customer_since", "tier"),
              dates=("customer_since",), section="profile"),
    TableSpec("products", "products", "product", "product_id",
              ("product_id", "product_name", "category", "usage_unit", "list_price_from_eur", "typical_segments",
               "description", "often_bought_with"), ints=("list_price_from_eur",), section="whitespace"),
    TableSpec("contracts", "contracts", "contracts", "contract_id",
              ("contract_id", "client_id", "contract_type", "start_date", "end_date", "term_months", "auto_renew",
               "notice_period_days", "arr_eur", "currency", "status", "signed_date"),
              ints=("term_months", "notice_period_days", "arr_eur"),
              dates=("start_date", "end_date", "signed_date"), section="contract"),
    TableSpec("contract_lines", "lines", "line", "line_id",
              ("line_id", "contract_id", "product_id", "annual_fee_eur", "included_units_monthly",
               "overage_rate_eur_per_unit"),
              ints=("annual_fee_eur", "included_units_monthly"), floats=("overage_rate_eur_per_unit",),
              business_key=("contract_id", "product_id"), section="contract"),
    TableSpec("usage_monthly", "usage", "usage", "usage_id",
              ("usage_id", "client_id", "product_id", "month", "units_used", "included_units", "source"),
              floats=("units_used", "included_units"),
              business_key=("client_id", "product_id", "month"), section="usage"),
    TableSpec("support_tickets", "tickets", "ticket", "ticket_id",
              ("ticket_id", "client_id", "product_id", "opened_date", "closed_date", "status", "priority",
               "category", "subject", "csat_score"),
              ints=("csat_score",), dates=("opened_date", "closed_date"), section="support"),
    TableSpec("crm_opportunities", "opps", "opp", "opp_id",
              ("opp_id", "client_id", "opp_type", "product_id", "stage", "amount_eur", "created_date",
               "expected_close_date", "owner", "next_step"),
              ints=("amount_eur",), dates=("created_date", "expected_close_date"), section="opportunities"),
    TableSpec("meeting_notes", "notes", "note", "note_id",
              ("note_id", "client_id", "meeting_date", "author", "title", "body"),
              dates=("meeting_date",), section="relationship"),
)
SPEC_BY_NAME = {s.name: s for s in SPECS}


@dataclass
class Data:
    clients: pd.DataFrame
    products: pd.DataFrame
    contracts: pd.DataFrame
    lines: pd.DataFrame
    usage: pd.DataFrame
    tickets: pd.DataFrame
    opps: pd.DataFrame
    notes: pd.DataFrame
    issues: list[DataIssue] = field(default_factory=list)

    def issues_for(self, client_id: str) -> list[DataIssue]:
        return [i for i in self.issues if i.client_id == client_id]


def cite(spec: TableSpec, row_id: str) -> str:
    return f"{spec.prefix}:{row_id}"


# --- loading --------------------------------------------------------------------
def read_raw(db_path: Path = DB_PATH) -> dict[str, pd.DataFrame]:
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as con:  # read-only (invariant 4)
        return {s.name: pd.read_sql(f"SELECT * FROM {s.name}", con) for s in SPECS}


@lru_cache(maxsize=2)
def load(db_path: Path = DB_PATH) -> Data:
    return prepare(read_raw(db_path))


def prepare(raw: dict[str, pd.DataFrame]) -> Data:
    """Pure: raw TEXT tables -> typed, de-duplicated tables plus the issues found. Missing tables become empty."""
    issues: list[DataIssue] = []
    frames = {s.attr: _clean_table(s, raw.get(s.name), issues) for s in SPECS}
    _attach_line_clients(issues, frames["contracts"], frames["lines"])
    return Data(**frames, issues=issues)


def _clean_table(spec: TableSpec, df: pd.DataFrame | None, issues: list[DataIssue]) -> pd.DataFrame:
    df = pd.DataFrame(columns=list(spec.columns)) if df is None else df.reindex(columns=list(spec.columns))
    df = df.astype(object).map(_blank_to_na)
    df = df.sort_values(list(spec.columns), key=lambda s: s.astype(str)).reset_index(drop=True)
    df = _drop_duplicates(spec, df, (spec.pk,), "duplicate_primary_key", issues)
    df = _drop_duplicates(spec, df, spec.business_key, "duplicate_business_key", issues)
    df = _cast(spec, df, issues)
    return df.reset_index(drop=True)


def _blank_to_na(value):
    if isinstance(value, str):
        value = value.strip()
        return value if value else pd.NA
    return pd.NA if value is None else value


# --- duplicates -------------------------------------------------------------------
def _drop_duplicates(spec, df, key, kind, issues):
    if df.empty or not key:
        return df
    mask = df.duplicated(list(key), keep=False)
    if not mask.any():
        return df
    value_cols = [c for c in spec.columns if c not in (spec.pk, *key)]
    for _, group in df[mask].groupby(list(key), sort=True):
        issues.append(_duplicate_issue(spec, group, key, kind, value_cols))
    return df.drop_duplicates(list(key), keep="first")  # df is sorted, so the lowest ID is kept


def _duplicate_issue(spec, group, key, kind, value_cols) -> DataIssue:
    ids = list(dict.fromkeys(group[spec.pk].astype(str)))  # unique, in order
    identical = len(group[value_cols].astype(str).drop_duplicates()) == 1
    where = ", ".join(f"{k}={group.iloc[0][k]}" for k in key)
    if identical and len(ids) == 1:
        msg = f"{spec.name} row {ids[0]} appears {len(group)} times; counted once."
    elif identical:
        msg = f"Duplicate rows for {where} in {spec.name} ({', '.join(ids)}); kept {ids[0]}, ignored the rest."
    else:
        kind = "conflicting_duplicate"
        msg = (f"Rows for {where} in {spec.name} disagree ({', '.join(ids)}); kept {ids[0]}. "
               f"The true value is uncertain.")
    client = group.iloc[0].get("client_id")
    return DataIssue(kind=kind, severity="low" if identical else "high", message=msg, table=spec.name,
                     source_ids=[cite(spec, i) for i in ids], client_id=None if pd.isna(client) else client,
                     sections=[spec.section])


# --- type casts ---------------------------------------------------------------------
def _cast(spec, df, issues):
    for col in spec.ints + spec.floats:
        parsed = pd.to_numeric(df[col], errors="coerce")
        _log_unparseable(spec, df, col, parsed, "a number", issues)
        df[col] = parsed.astype("Int64" if col in spec.ints else "Float64")
    for col in spec.dates:
        parsed = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
        _log_unparseable(spec, df, col, parsed, "a date", issues)
        df[col] = parsed
    return df


def _log_unparseable(spec, df, col, parsed, what, issues):
    bad = df[df[col].notna() & parsed.isna()]
    for _, row in bad.iterrows():
        client = row.get("client_id")
        issues.append(DataIssue(
            kind="unparseable_value", severity="medium", table=spec.name, sections=[spec.section],
            message=f"{spec.name} {row[spec.pk]}: '{col}' could not be read as {what}; treated as unknown.",
            source_ids=[cite(spec, row[spec.pk])], client_id=None if pd.isna(client) else client))


def _attach_line_clients(issues, contracts, lines):
    """contract_lines has no client_id; look it up through the contract so issues can be filtered per client."""
    contract_client = dict(zip(contracts["contract_id"], contracts["client_id"]))
    line_contract = dict(zip(lines["line_id"], lines["contract_id"]))
    for issue in issues:
        if issue.table == "contract_lines" and issue.client_id is None and issue.source_ids:
            line_id = issue.source_ids[0].split(":", 1)[1]
            issue.client_id = contract_client.get(line_contract.get(line_id))
