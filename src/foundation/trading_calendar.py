"""Separate execution permissions from statistical observations; never drop bars."""
import os

import numpy as np
import pandas as pd


def _flag(name, default):
    value = os.getenv(name, default).lower()
    if value not in {"true", "false", "1", "0"}:
        raise ValueError(f"{name}: expected true/false")
    return value in {"true", "1"}


def policy():
    return {"trade_saturday": _flag("ALPHA_TRADE_SATURDAY", "false"),
            "trade_sunday": _flag("ALPHA_TRADE_SUNDAY", "false"),
            "sunday_metrics": _flag("ALPHA_SUNDAY_METRICS", "true"),
            "timezone": "Europe/Moscow"}


def execution_indicators(calendar):
    return (f"Execution indicators ({calendar['timezone']}, 1=allowed, 0=closed): "
            f"trade_saturday={int(calendar['trade_saturday'])}, trade_sunday={int(calendar['trade_sunday'])}.")


def _allowed(index, *, saturday, sunday):
    dates = pd.DatetimeIndex(index)
    if dates.tz is not None:
        dates = dates.tz_convert("Europe/Moscow")
    days = dates.dayofweek
    return np.asarray(((days != 5) | saturday) & ((days != 6) | sunday))


def trading_mask(index):
    calendar = policy()
    return _allowed(index, saturday=calendar["trade_saturday"], sunday=calendar["trade_sunday"])


def metric_mask(index):
    return _allowed(index, saturday=True, sunday=policy()["sunday_metrics"])


def metric_observations(series):
    """Filter after lags/returns are computed, without moving Sunday PnL to Monday."""
    return series.loc[metric_mask(series.index)]


def block_exits(active, dates):
    """Liquidate before reserved gaps on the last permitted execution bar."""
    active = np.asarray(active, dtype=bool)
    exits = np.zeros(len(active), dtype=bool)
    permitted = trading_mask(dates)
    last = None
    for i in range(len(active)):
        if not active[i]:
            last = None
            continue
        if permitted[i]:
            last = i
        if i + 1 < len(active) and not active[i + 1] and last is not None:
            exits[last] = True
    return exits
