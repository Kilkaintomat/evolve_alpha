from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, RANK, REGBETA, DELTA, TS_RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market return data
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # Calculate midpoint price for momentum
    mid = (h + l) / 2

    # Momentum: 10-period delta to capture daily/multi-day structural trends
    momentum = DELTA(mid, 10)

    # Liquidity proxy: range-weighted relative volume rank
    # Using TS_RANK(volume) provides a more stable liquidity signal than raw price-range/volume ratio
    vol_rank = TS_RANK(v, 60)
    vol_proxy = (h - l) * vol_rank

    # Raw signal: interaction between price momentum and range-weighted liquidity
    raw_signal = momentum * vol_proxy

    # ZSCORE normalization ensures cross-sectional stability before smoothing
    norm_signal = ZSCORE(raw_signal)

    # EMA Smoothing: Increased to 40 bars to reduce turnover and high-frequency noise
    smoothed_signal = EMA(norm_signal, 40)

    # Market Neutralization: Residualize the signal against market returns
    # Window reduced to 30 bars to improve responsiveness to beta shifts
    beta = REGBETA(smoothed_signal, mkt_ret, 30)
    neutral_signal = smoothed_signal - beta * mkt_ret

    # Rank the final residualized signal to normalize across the cross-section
    return RANK(neutral_signal)