"""At 19:30 MSK fade the pair's most recent deviation from its intraday mean."""
from datetime import timedelta

import numpy as np
import pandas as pd


def generate(bars, symbols, parameters):
    if len(symbols) != 2:
        raise ValueError("Evening pair requires two symbols")
    validity = parameters["validity"]
    weight = float(parameters["weight"])
    if validity not in ("intraday", "overnight") or not 0 < weight <= .5:
        raise ValueError("Expected intraday/overnight validity and a leg weight in (0, 0.5]")
    prices = bars.pivot(index="bar_end", columns="symbol", values="close")[symbols].dropna()
    prices.index = prices.index.tz_convert("Europe/Moscow")
    rows = []
    for date, day in prices.groupby(prices.index.date):
        decision = pd.Timestamp(f"{date} 19:30", tz="Europe/Moscow")
        observed = day.loc[:decision]
        if observed.empty:
            continue
        ratio = np.log(observed.iloc[:, 0] / observed.iloc[:, 1])
        direction = np.sign(ratio.mean() - ratio.iloc[-1])
        # An explicit deadline also lets the demo show a decision made after its session.
        expiry_date = date + timedelta(days=int(validity == "overnight"))
        expiry = pd.Timestamp(f"{expiry_date} 18:30", tz="Europe/Moscow")
        for symbol, leg in zip(symbols, (weight, -weight), strict=True):
            rows.append((decision, expiry, symbol, direction * leg))
    return pd.DataFrame(rows, columns=["decision_at", "valid_until", "symbol", "weight"]).astype(
        {"decision_at": prices.index.dtype, "valid_until": prices.index.dtype, "symbol": "string", "weight": "float64"})
