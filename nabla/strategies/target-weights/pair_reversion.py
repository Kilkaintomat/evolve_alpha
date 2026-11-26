"""Trade a pair when its log price ratio deviates from its preceding mean."""
import math

import numpy as np
import pandas as pd


def entry_volatility_bps(ratio, lookback):
    continuous = ratio.index.to_series().diff().eq(pd.Timedelta(minutes=1))
    returns = ratio.diff().where(continuous)
    return returns.rolling(lookback).std(ddof=0) * 10000


def generate(bars, symbols, parameters):
    if len(symbols) != 2:
        raise ValueError("Pair strategy requires exactly two symbols in configured leg order")
    lookback = parameters["lookback"]
    entry, exit_band, size = (float(parameters[k]) for k in ("entry", "exit", "weight"))
    if (type(lookback) is not int or lookback < 2 or not all(map(math.isfinite, (entry, exit_band, size)))
            or not 0 <= exit_band < entry or not 0 < size <= 0.5):
        raise ValueError("Invalid pair parameters")
    prices = bars.pivot(index="bar_end", columns="symbol", values="close")[symbols].dropna()
    ratio = np.log(prices.iloc[:, 0] / prices.iloc[:, 1])
    deviation = ratio - ratio.shift().rolling(lookback).mean()
    threshold = parameters.get("max_entry_vol_bps")
    if threshold is not None:
        if type(threshold) not in (int, float) or not math.isfinite(threshold) or threshold < 0:
            raise ValueError("max_entry_vol_bps must be a finite nonnegative number")
        eligible = entry_volatility_bps(ratio, lookback).le(threshold)
    direction = 0
    published = 0
    rows = []
    for timestamp, value in deviation.dropna().items():
        target = direction
        if direction == 0 and abs(value) >= entry:
            target = -1 if value > 0 else 1
        elif direction and direction * value >= -exit_band:
            target = 0
        if target != direction:
            direction = target
            # A skipped baseline entry stays flat for this whole trade cycle.
            if target and threshold is not None and not eligible.at[timestamp]:
                continue
            if target == published:
                continue
            published = target
            for symbol, weight in zip(symbols, (target * size, -target * size), strict=True):
                rows.append((timestamp, symbol, weight))
    return pd.DataFrame(rows, columns=["decision_at", "symbol", "weight"]).astype(
        {"decision_at": bars.bar_end.dtype, "symbol": "string", "weight": "float64"})
