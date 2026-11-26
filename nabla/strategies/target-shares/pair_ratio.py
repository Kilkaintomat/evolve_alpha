"""Fixed-threshold CHMF/NLMK pair for the independent execution example."""
import math

import pandas as pd


def generate(bars, symbols, parameters):
    if set(symbols) != {"CHMF", "NLMK"}:
        raise ValueError("Pair requires CHMF and NLMK")
    entry, exit_ratio = parameters["entry_ratio"], parameters["exit_ratio"]
    if not (0 < entry < exit_ratio and math.isfinite(exit_ratio)):
        raise ValueError("Expected finite 0 < entry_ratio < exit_ratio")
    left, right, minutes = (parameters[k] for k in ("chmf_shares", "nlmk_shares", "valid_minutes"))
    if any(type(v) is not int or v <= 0 for v in (left, right, minutes)):
        raise ValueError("Leg sizes and validity must be positive integers")
    prices = bars.pivot(index="bar_end", columns="symbol", values="close").reindex(columns=["CHMF", "NLMK"]).dropna()
    rows = []
    entered = False
    for when, ratio in (prices.CHMF / prices.NLMK).items():
        if not entered and ratio < entry:
            entered = True
        elif entered and ratio >= exit_ratio:
            entered = False
        else:
            continue
        decision_id = "pair-" + when.isoformat()
        until = when + pd.Timedelta(minutes=minutes)
        rows.append((decision_id, when, until, "CHMF", left if entered else 0))
        rows.append((decision_id, when, until, "NLMK", -right if entered else 0))
    return pd.DataFrame(rows, columns=["decision_id", "decision_at", "valid_until", "symbol", "target_shares"]).astype(
        {"decision_id": "string", "decision_at": bars.bar_end.dtype, "valid_until": bars.bar_end.dtype,
         "symbol": "string", "target_shares": "int64"})
