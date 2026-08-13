from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation (30-day)
    flow = RANK(CORR(ret, vol, 30))

    # 2. Daily Mean Reversion: 5-day return rank reversal
    # Captures short-term exhaustion (mean reversion anomaly)
    mean_rev = -RANK(ret.rolling(5).sum())

    # 3. Overnight Gap: Information from open-to-close jumps
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 4. Microstructure: Parkinson range volatility
    def get_parkinson(h, l, window):
        # Parkinson range vol is a robust estimator for intraday volatility
        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
        
    vol_short = get_parkinson(high, low, 5)
    vol_long = get_parkinson(high, low, 60)
    micro_exhaust = RANK(vol_short / (vol_long + 1e-6))

    # 5. Liquidity-Gating: Relative volume turnover rank
    # Replaces rigid Amihud to reduce style correlation and improve coverage
    liquidity_gate = RANK(turnover_ratio.rolling(60).mean())

    # 6. Composite signal: Combine flow, gap, reversal, and exhaustion
    # Multiplied by liquidity_gate to focus on liquid, high-turnover names
    raw_signal = (flow + overnight_gap + mean_rev - micro_exhaust) * liquidity_gate

    # 7. Temporal Decay: Reduced window (15) for faster adaptability
    # Improves responsiveness to market regime changes per mutation guidance
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final ranking
    return RANK(smoothed)