"""Resolve a citation like 'ticket:T-0123' to a short text of the source row (for the L2 verifier and evidence)."""
import pandas as pd

from src.db import SPECS, Data

PREFIX_TO_SPEC = {s.prefix: s for s in SPECS}


def source_text(data: Data, citation: str) -> str | None:
    prefix, _, row_id = citation.partition(":")
    spec = PREFIX_TO_SPEC.get(prefix)
    if spec is None:
        return None
    df = getattr(data, spec.attr)
    row = df[df[spec.pk] == row_id]
    if row.empty:
        return None
    return "; ".join(f"{k}={_fmt(v)}" for k, v in row.iloc[0].items() if pd.notna(v))


def _fmt(v):
    return v.strftime("%Y-%m-%d") if isinstance(v, pd.Timestamp) else v
