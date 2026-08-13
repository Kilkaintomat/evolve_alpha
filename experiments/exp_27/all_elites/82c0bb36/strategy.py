from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation (30-day window)
    # Identifies persistent flow-driven trends through price-volume interaction
    flow = RANK(CORR(ret, vol, 30))

    # 2. Overnight Gap: Information from open-to-close jumps
    # Captured via rank normalization to enhance cross-sectional variance
    overnight_gap = RANK(open_p / close.shift(1) - 1)

    # 3. Short-term Mean Reversion: 5-day return reversal
    # Captures intraday exhaustion/reversion, faster than flow or gap signals
    reversal = -TS_RANK(ret, 5)

    # 4. Liquidity-Gating: Relative volume rank
    # Using relative turnover (vol vs 60-day median) to isolate liquid names
    # This is more robust than Amihud for reducing style correlation
    med_vol = vol.rolling(60).median()
    liquidity_gate = RANK(vol / (med_vol + 1e-6))

    # 5. Composite signal: Multiplicative combination to isolate states of strength
    # Combine flow, gap, and reversal, dampened by tradeable liquidity
    raw_signal = (flow + overnight_gap + reversal) * liquidity_gate

    # 6. Temporal Decay: Reduced to 20-bar to increase responsiveness
    # Shorter decay addresses high rank autocorr and improves signal decay horizon
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final ranking ensures stable beta-neutral projection
    return RANK(smoothed)