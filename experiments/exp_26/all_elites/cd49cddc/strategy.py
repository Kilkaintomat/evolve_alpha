from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: 180-day DECAYLINEAR for persistent signal
    vol_baseline = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_baseline + 1e-9)), 180)

    # 2. Structural Anchor: 252-day mean-reversion anchor
    # Prevents momentum from over-extending by providing a dampening signal
    mean_rev = (close / close.rolling(252).mean()) - 1.0
    
    # 3. Amihud Liquidity Anomaly: Capture risk premia via abs_ret / value
    # Use 60-day mean to represent structural illiquidity
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    
    # 4. Signal Synthesis: Combine trend, mean-reversion, and amihud penalty
    # Use ZSCORE to normalize cross-sectionally before final smoothing
    raw_signal = (0.7 * ZSCORE(trend) - 0.2 * ZSCORE(mean_rev) - 0.3 * ZSCORE(amihud))
    
    # 5. Final Smoothing: EMA to reduce turnover and increase autocorrelation
    smoothed_signal = EMA(raw_signal, 10)
    
    # 6. Final Ranking for Beta-Neutral book execution
    return RANK(smoothed_signal)