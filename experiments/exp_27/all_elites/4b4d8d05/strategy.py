from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation (30-day window)
    # Captures persistent trends driven by institutional flow.
    flow = RANK(CORR(ret, vol, 30))

    # 2. Reversal Component: Use 5-day return rank to capture short-term mean reversion.
    # This addresses the excessive signal persistence (high autocorrelation).
    reversal = -RANK(ret.rolling(5).mean())

    # 3. Overnight Gap: Information from open-to-close jumps.
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 4. Volatility-Exhaustion: Parkinson volatility range.
    # Measures price exhaustion without being overly style-correlated.
    def get_parkinson(h, l, window):
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    micro_exhaust = RANK(vol_short / (vol_long + 1e-6))

    # 5. Composite signal: Multiplicative interaction ensures alignment of signals.
    # Using a 20-day decay window to improve responsiveness to intraday price-volume anomalies.
    raw_signal = (flow + overnight_gap + reversal - micro_exhaust)
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 6. Final normalization using ZSCORE for cross-sectional stability.
    # Ensures the signal is centered and scaled before beta-neutral projection.
    return ZSCORE(smoothed)