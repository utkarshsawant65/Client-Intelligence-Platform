"""Helpers shared by tools: building Facts and formatting display strings consistently.

The display string is exactly what the renderer substitutes for {{F<n>}}, so it must read well inside a sentence.
"""
import pandas as pd

from src.models import Fact


def fact(key, label, value, display, sources, unit="") -> Fact:
    return Fact(key=key, label=label, value=_plain(value), unit=unit, display=display,
                source_ids=sorted(set(sources)))


def _plain(value):
    """Convert numpy/pandas scalars to plain Python for JSON evidence."""
    if value is None or (not isinstance(value, (str, list)) and pd.isna(value)):
        return None
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    if hasattr(value, "item"):
        return value.item()
    return value


def eur(v) -> str:
    return f"€{v:,.0f}"


def eur_change(v) -> str:
    return f"{'+' if v >= 0 else '-'}€{abs(v):,.0f}"


def pct_change(v) -> str:
    return f"{v:+.1f}%"


def pct(v) -> str:
    return f"{v:.1f}%"


def day(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def rel_days(n: int) -> str:
    if n == 0:
        return "today"
    return f"in {n} days" if n > 0 else f"{-n} days ago"


def change_pct(new, old):
    """Percentage change, or None when the base is missing or zero."""
    if old is None or new is None or pd.isna(old) or pd.isna(new) or old == 0:
        return None
    return (new - old) / old * 100


def ids(prefix: str, values) -> list[str]:
    return [f"{prefix}:{v}" for v in values]
