from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, ZSCORE, TS_STD, SIGNEDPOWER, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure and momentum signals
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Rank-based Momentum (Slow, stable trend component)
    # Using a 60-day window provides a stable signal that is less prone to day-to-day noise
    momentum = RANK(c) - RANK(SHIFT(c, 60))

    # 2. Volume-Price Divergence (Amihud-style liquidity/flow indicator)
    # High return/volume correlation indicates trend conviction versus exhaustion
    rank_ret = RANK(ret)
    rank_vol = RANK(v)
    v_p_divergence = CORR(rank_ret, rank_vol, 30)

    # 3. Composite Signal Construction
    # Blend momentum and microstructure flow to diversify signal origins
    raw_signal = momentum * 0.6 + v_p_divergence * 0.4

    # 4. Volatility Management
    # Use SIGNEDPOWER to dampen outlier influence, preventing high-volatility names from dominating
    vol_proxy = TS_STD(ret, 20)
    vol_adj = SIGNEDPOWER(raw_signal / (vol_proxy + 1e-9), 0.5)

    # 5. Smoothing and Final Ranking
    # DECAYLINEAR(60) ensures the signal has a long information horizon,
    # which helps reduce the excessively high signal churn observed in parent models.
    smoothed = DECAYLINEAR(vol_adj, 60)

    return RANK(smoothed)