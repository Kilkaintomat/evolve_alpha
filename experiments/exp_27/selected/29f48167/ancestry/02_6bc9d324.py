from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = close.shift(1)

    # 1. Institutional Flow Proxy: Return-Volume correlation
    # Captured via 30-day window to identify persistent flow-driven trends
    flow = RANK(CORR(ret, val, 30))

    # 2. Refined Overnight Gap + Intraday Mean Reversion
    # Combining gap with short-term return reversal to capture intraday dynamics
    overnight_gap = RANK(open_p / c_prev - 1)
    mean_reversion = -1 * TS_RANK(ret, 5)
    gap_component = overnight_gap + mean_reversion

    # 3. Microstructure: Parkinson-style volatility normalized by a 60-bar trend
    def get_parkinson(h, l, window):
        # Parkinson range to proxy exhaustion
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    micro_exhaust = RANK(vol_short / (vol_long + 1e-6))

    # 4. Liquidity-Gating: Refined Amihud ratio
    # Captures true price impact; lower liquidity dampens signal noise
    amihud = RANK((ret.abs() / (val + 1e-6)).rolling(60).mean())
    liquidity_gate = 1.0 - amihud

    # 5. Composite signal: Combine flow, gap/reversion, and exhaustion
    # Multiplied by liquidity_gate to ensure signal is strong only in liquid environments
    raw_signal = (flow + gap_component - micro_exhaust) * liquidity_gate

    # 6. Temporal Decay: 15-bar decay for increased responsiveness
    # Reduced window addresses excessive lag and improves rank IC decay horizon
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final ranking for optimal cross-sectional projection
    return RANK(smoothed)