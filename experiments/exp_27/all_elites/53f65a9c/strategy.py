from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Flow component: capture institutional participation via return-volume correlation
    # Using a 30-day window to balance persistence and signal noise
    ret = close.pct_change()
    flow = CORR(ret, vol, 30)

    # 2. Information gap: capture overnight sentiment shift relative to range
    gap = (open_p / prev_close) - 1
    
    # 3. Abnormal volume component: liquidity-driven anomaly capture
    # Signals institutional rebalancing intensity
    vol_ma = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_ma + 1e-9)

    # 4. Volatility-normalized alpha construction
    # Use EMA-based range volatility for responsive scaling
    log_range = (np.log(high / low).clip(lower=1e-6)**2)
    vol_adj = EMA(log_range, span=20).pow(0.5)

    # 5. Composite signal: blend flow and gap, modulated by abnormal volume
    # Non-linear interaction: sign(flow) * gap isolates overnight persistence
    raw_signal = ((flow + np.sign(flow) * gap) * abnormal_vol) / (vol_adj + 1e-6)

    # 6. Temporal decay: 30-bar window provides better responsiveness than 50-bar
    # This reduces factor_autocorr_raw toward the goal of <0.9
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional ranking for the beta-neutral projection subspace
    # Using RANK directly to avoid excessive tail compression
    return RANK(smoothed)