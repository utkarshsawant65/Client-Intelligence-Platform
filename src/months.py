"""Month arithmetic on 'YYYY-MM' strings (the grain of usage_monthly)."""
from datetime import date


def to_month(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def shift(month: str, n: int) -> str:
    y, m = map(int, month.split("-"))
    idx = y * 12 + (m - 1) + n
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def last_complete_month(as_of: date) -> str:
    """Usage is complete up to the month before as_of."""
    return shift(to_month(as_of), -1)


def month_range(first: str, last: str) -> list[str]:
    """Inclusive list of months; empty if first > last."""
    out, m = [], first
    while m <= last:
        out.append(m)
        m = shift(m, 1)
    return out


def month_start(month: str):
    import pandas as pd
    return pd.Timestamp(f"{month}-01")


def month_end(month: str):
    import pandas as pd
    return month_start(month) + pd.offsets.MonthEnd(0)
