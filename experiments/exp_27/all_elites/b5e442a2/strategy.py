from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow Proxy: Ret-Vol correlation as sentiment
    # Captured via 30nd window to align with institutional execution frequency
    flow = RANK(CORR(ret, vol, 30))

    # 2. Daily mean reversion: Capture short-term exhaustion
    # TS_RANK of 5-day return identifies over-extended price moves
    reversion = -RANK(TS_RANK(ret, 5))

    # 3. Overnight Gap: Information from open-to-close jumps
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 4. Parkinson-style volatility normalized by trend
    # Provides volatility range proxy independent of direct price trend
    def get_parkinson(h, l, window):
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    micro_exhaust = RANK(vol_short / (vol_long + 1e-6))

    # 5. Liquidity-Gating: Replace rigid Amihud with relative volume rank
    # Ensures the signal is active only in liquid regimes without over-suppressing
    rel_vol = RANK(vol / TS_MEAN(vol, 60))

    # 6. Composite signal: Blend trend, reversion, gap, and volume-gate
    # Additive structure ensures independent contributions from different anomalies
    raw_signal = (flow + overnight_gap - micro_exhaust + reversion) * rel_vol

    # 7. Temporal Decay: 15-bar decay for increased responsiveness
    # Reduced window improves the decay horizon and agility in fast markets
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final ranking for optimal cross-sectional projection
    return RANK(smoothed)