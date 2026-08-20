from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation
    # Rank-based correlation prevents outliers from skewing the institutional signal
    flow = RANK(CORR(ret, vol, 30))

    # 2. Overnight Gap: Information from open-to-close jumps
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Microstructure: Parkinson Volatility relative to Highs
    # Using distance-from-high (price/high) combined with volatility to capture exhaustion
    def get_parkinson(h, l, window):
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    vol_regime = vol_short / (vol_long + 1e-6)
    dist_high = close / high.rolling(20).max()
    micro_exhaust = RANK(dist_high * vol_regime)

    # 4. Liquidity Filter: Amihud ratio (abs_ret / value) to gate signals by institutional cost
    # Using 60-bar mean to ensure stable liquidity estimation
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_gate = RANK(-amihud) # Prefer higher liquidity (lower amihud)

    # 5. Composite signal: Combine microstructure, flow, and liquidity gating
    # Abnormal volume helps filter for active participation
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))
    raw_signal = (flow + overnight_gap - micro_exhaust) * abnormal_vol * liquidity_gate

    # 6. Temporal Decay: Increased to 60-bar decay to reduce annual turnover and churn
    # This stabilizes the ranking and improves the turnover regularizer score
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final ranking and ZSCORE for optimal projection subspace
    return ZSCORE(RANK(smoothed))