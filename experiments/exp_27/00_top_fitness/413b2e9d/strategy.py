from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Flow component: capture institutional participation via return-volume correlation
    ret = close.pct_change()
    flow = CORR(ret, vol, 30) # 30-day window balances persistence

    # 2. Information gap: capture overnight sentiment shift
    gap = (open_p / prev_close) - 1

    # 3. Macro gate: modulate signal by Brent and USDRUB correlation to capture regime shifts
    # Using absolute correlation to detect regime sensitivity regardless of direction
    brent_ret = brent.pct_change()
    usdrub_ret = usdrub.pct_change()
    macro_gate = (CORR(ret, brent_ret, 40).abs() + CORR(ret, usdrub_ret, 40).abs()) / 2

    # 4. Volatility normalization: use Parkinson range for robust dispersion estimation
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).mean().pow(0.5)

    # 5. Composite signal: blend flow and gap, modulated by macro regime, normalized by vol
    # Sign interaction ensures overnight sentiment is aligned with the prevailing flow trend
    raw_signal = ((flow + np.sign(flow) * gap) * (1 + macro_gate)) / (vol_adj + 1e-6)

    # 6. Temporal decay: reduced to 30-bar window to improve responsiveness and lower persistence
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional normalization for the beta-neutral projection subspace
    return ZSCORE(RANK(smoothed))