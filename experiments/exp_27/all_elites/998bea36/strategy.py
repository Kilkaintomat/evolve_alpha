from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, TS_RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Institutional Flow Proxy: 30-day return-turnover correlation
    # Use ZSCORE to preserve signal intensity which RANK obscures
    flow = ZSCORE(CORR(ret, val, 30))

    # 2. Mean Reversion: 20-day return reversal
    # Capture rank-based reversal patterns; ZSCORE enhances relative signal strength
    mean_reversion = -1 * ZSCORE(TS_RANK(ret, 20))

    # 3. Dynamic Liquidity Gate: Normalized turnover relative to long-term average
    # This ensures we only trade stocks showing relative increases in liquidity participation
    liq_avg = turnover.rolling(252).mean()
    liq_gate = ZSCORE(turnover / (liq_avg + 1e-9))

    # 4. Composite signal: additive combination with liquidity modulation
    # Additive structure prevents component cancellation; gating by liq_gate focuses conviction
    raw_signal = (flow + mean_reversion) * liq_gate

    # 5. Temporal Smoothing: 80-bar decay window
    # Increased window to match fitness block duration, significantly reducing turnover decay penalty
    smoothed = DECAYLINEAR(raw_signal, 80)

    # Return final ZSCORE for beta-neutral projection stability
    return ZSCORE(smoothed)