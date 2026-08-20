from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_SUM, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Decay-Weighted Trend Momentum (120d)
    # Volume-weighting captures high-conviction institutional flow
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 120)

    # 2. Volume-Weighted Overnight Gap
    # Captures sentiment shifts at market open, adjusted for relative volume
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * vol_norm

    # 3. Decay-Weighted Parkinson Volatility Dampener
    # Replaces simple rolling mean to better reflect recent risk shifts
    parkinson = (np.log(high) - np.log(low)).pow(2)
    vol_raw = EMA(parkinson, 60).pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_raw).clip(0, None))

    # 4. Trend Consensus Filter
    # Ensures momentum aligns with recent market breadth to improve Martin ratio
    consensus = TS_SUM(SIGN(ret), 20)
    consensus_filter = (consensus / 20.0).abs()

    # 5. Signal Synthesis
    # Trend (0.6) and Gap (0.4) provide a dual-horizon alpha modulated by risk and consensus
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(gap_signal)) * vol_dampener * consensus_filter

    # 6. Final Ranking
    # Reduced smoothing window (EMA 3) for increased signal freshness and responsiveness
    return RANK(EMA(raw_signal, 3))