from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volume-Weighted Overnight Gap with Volatility Normalization
    # Dividing by TS_STD normalizes signal strength across varying volatility regimes
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (volume / (vol_mean + 1e-6))
    # Normalize by trailing return volatility to improve signal reliability
    gap_v_adj = gap_conviction / (TS_STD(ret, 20) + 1e-6)
    # Extended EMA (20-bar) to reduce signal turnover/churn
    gap_signal = EMA(ZSCORE(gap_v_adj), 20)
    
    # 2. Refined Corwin-Schultz spread estimator
    # Capture microstructure frictions; DECAYLINEAR replaces simple mean for better recency-weighting
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # Use DECAYLINEAR to smooth the spread signal, prioritizing recent observations
    illiquidity_proxy = DECAYLINEAR(spread.clip(0, spread.rolling(60).quantile(0.9)), 20)
    
    # 3. Multiplicative interaction: Gap signal scaled by filtered illiquidity
    # Interaction term combines directional gap sentiment with liquidity cost constraints
    raw_signal = gap_signal * ZSCORE(illiquidity_proxy)
    
    # 4. Final ZSCORE and ranking for cross-sectional stability
    # Ensures the output is a robust, normalized rank ready for the B2 projection
    return ZSCORE(raw_signal)