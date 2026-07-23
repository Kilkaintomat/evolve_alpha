from __future__ import annotations

import pandas as pd
from helper import RANK, REGBETA, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series
    px = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()
    turnover = panel["turnover"].unstack("secid")

    # 2. Get beta to market over a robust half-year window
    # Using a 126-bar window as suggested by lineage for regime adaptability
    beta = REGBETA(ret, mkt, 126)

    # 3. Construct a market-residualized price proxy
    # This strips market-beta momentum, preventing style cloning
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))
    # Cumulate residual returns to find the clean residual price trend path
    resid_px = resid_ret.cumsum()

    # 4. Measure trend agreement across slow, robust horizons
    # Ignoring fast (5, 10, 20) horizons to prevent high turnover
    horizons = (40, 80, 120, 200)
    blend = None
    for lag in horizons:
        # Distance of residual price from its rolling moving average
        dist = resid_px - TS_MEAN(resid_px, lag)
        # Rank the distance cross-sectionally
        sig = RANK(dist)
        blend = sig if blend is None else blend + sig

    mean_blend = blend / len(horizons)

    # 5. Volumetric interaction:
    # Scale the trend by rolling average turnover to focus on liquid-backed trends
    liq_support = TS_MEAN(turnover, 63)
    raw_signal = mean_blend * liq_support

    # 6. Apply smoothing to final ranks to enforce slow decay
    # This suppresses daily ranking jitter and keeps turnover optimal
    smoothed_signal = EMA(RANK(raw_signal), 40)

    return RANK(smoothed_signal)