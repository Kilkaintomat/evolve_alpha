"""Checks for return accumulation and discontinuities; never smooth or hide returns."""
from __future__ import annotations

import numpy as np
import pandas as pd


def check_curve(net: pd.Series, equity: pd.Series | None = None, *, reinvest=True) -> dict:
    if net.empty:
        raise ValueError("cannot plot an empty return series")
    if not isinstance(net.index, pd.DatetimeIndex) or not net.index.is_unique or not net.index.is_monotonic_increasing:
        raise ValueError("return dates must be unique and sorted; check partition joins")
    if not np.isfinite(net.to_numpy()).all():
        raise ValueError("returns contain NaN/inf; handle missing observations before accumulation")
    expected = (1 + net).cumprod() if reinvest else 1 + net.cumsum()
    if equity is not None:
        if not equity.index.equals(net.index) or not np.allclose(equity, expected, rtol=1e-8, atol=1e-10):
            raise ValueError("equity differs from accumulated net returns; check window resets and initial fees")
    gaps = net.index.to_series().diff().dt.days
    return {"start": str(net.index.min().date()), "end": str(net.index.max().date()),
            "bars": len(net), "reinvestment": reinvest,
            "gaps_over_7_calendar_days": [str(x.date()) for x in gaps[gaps > 7].index],
            "moves_over_10pct": [str(x.date()) for x in net[net.abs() > 0.1].index],
            "max_abs_daily_return": float(net.abs().max()), "accumulation_ok": True}
