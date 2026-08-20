from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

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
    # Captured via 30-day window to identify persistent flow-driven trends
    flow = RANK(CORR(ret, vol, 30))

    # 2. Overnight Gap: Information from open-to-close jumps
    # Using rank to normalize cross-sectional variance
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Microstructure: Normalized High-Low range to proxy exhaustion
    # Parkinson-style volatility normalized by a 60-bar trend
    def get_parkinson(h, l, window):
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    micro_exhaust = RANK(vol_short / (vol_long + 1e-6))

    # 4. Liquidity-Gating: Replace abnormal volume with rank-based Amihud ratio
    # Captures true price impact; lower liquidity (higher Amihud) dampens the signal noise
    amihud = RANK((ret.abs() / (val + 1e-6)).rolling(60).mean())
    liquidity_gate = 1.0 - amihud

    # 5. Composite signal: Combine flow, gap, and exhaustion components
    # Multiplied by liquidity_gate to ensure signal is only strong in liquid environments
    raw_signal = (flow + overnight_gap - micro_exhaust) * liquidity_gate

    # 6. Temporal Decay: 60-bar decay for increased stability
    # Extended window addresses excessive turnover and aligns with observed decay horizon
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final ranking for optimal cross-sectional projection in beta-neutral book
    return RANK(smoothed)