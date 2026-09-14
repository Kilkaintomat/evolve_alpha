from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, REGBETA, EMA, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format (begin x secid)
    # Using adj_close/ret for momentum and volume for liquidity shocks
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")

    # 1. Market-Neutral Residual Momentum:
    # Calculate beta against the market over 50 hours to isolate idiosyncratic movement.
    beta = REGBETA(ret, mkt_ret, 50)
    # Calculate residual returns: actual return minus beta-adjusted market return.
    residual_ret = ret - beta * mkt_ret
    # Aggregate 10-hour residual momentum for trend capture.
    momentum = TS_SUM(residual_ret, 10)

    # 2. Volume Shock:
    # Ratio of current volume to 60-hour average captures relative liquidity spikes.
    vol_mean = TS_MEAN(volume, 60)
    vol_shock = volume / vol_mean

    # 3. Combined Rank Signal:
    # Multiplicative combination of momentum and volume shocks, both cross-sectionally ranked.
    # This enforces market neutrality in the ranking and stabilizes the distribution.
    raw_signal = RANK(momentum) * RANK(vol_shock)

    # 4. Smoothing:
    # Apply EMA to reduce high-frequency churn and turnover penalty.
    # A 5-hour span provides a balance between reactivity and stability.
    return EMA(raw_signal, 5)