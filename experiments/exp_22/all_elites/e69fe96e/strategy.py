from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data fields for microstructure-based signal construction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure anomaly: Volume-scaled Price-VWAP deviation.
    # Captures liquidity-induced price pressure: price relative to volume discovery.
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Parkinson Volatility: Robust intraday risk estimate.
    # Measures intraday price range; used to scale down high-risk names that contribute to drawdowns.
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 40)

    # 3. Composite Signal: Combining mean-reversion with liquidity weighting.
    # Inverting the deviation (negative sign) to play the mean-reversion edge.
    # Scaling by inverse volatility (vol_dampener) penalizes unstable names.
    raw_signal = -1.0 * liquidity_dev / (vol_dampener + 1e-9)

    # 4. Final Ranking: Cross-sectional normalization for stable long-only book allocation.
    # Using ZSCORE before RANK to enhance the separation of tails while maintaining robustness.
    return RANK(ZSCORE(raw_signal))