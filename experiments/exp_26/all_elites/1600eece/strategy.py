from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 120-day decay to reduce signal noise and turnover
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Price-Volume interplay: Correlation between returns and volume to gauge conviction 
    # A positive correlation typically indicates a momentum-driven trend that is more likely to persist
    pv_corr = TS_CORR(ret, vol, 60)

    # 3. Volatility Gate: Rank-based Parkinson dampening for stability
    # Squaring the rank-based gate makes it more aggressive against high-vol names
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 4. Microstructure: Close-to-VWAP reversion to hedge momentum
    # Re-weighted to -0.2 to limit churn while keeping the mean-reverting edge
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend, volume conviction, and microstructure
    # Using ZSCORE for robust cross-sectional balancing
    raw_signal = (0.6 * ZSCORE(trend) + 0.2 * ZSCORE(pv_corr) - 0.2 * ZSCORE(micro_reversion)) * vol_gate

    # 6. Final Rank output for beta-neutral execution
    return RANK(raw_signal)