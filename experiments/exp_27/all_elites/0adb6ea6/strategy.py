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
    fx = panel['usdrub'].unstack('secid')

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

    # 4. Macro Condition: USDRUB trend sign-flip
    # Adjusting signal based on the recent FX trend to help the short-leg profitability
    fx_trend = np.sign(fx.pct_change(10).rolling(20).mean())

    # 5. Composite signal: Combine microstructure, flow, and macro-conditioning
    # Abnormal volume acts as a filter for liquidity-driven participation
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))
    raw_signal = (flow + overnight_gap - micro_exhaust) * abnormal_vol * fx_trend

    # 6. Temporal Decay: 15-bar decay for increased responsiveness
    # Reduced decay window to capture alpha faster while maintaining enough stability
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final ranking and ZSCORE for optimal projection subspace
    return ZSCORE(RANK(smoothed))