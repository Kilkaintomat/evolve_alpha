from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    prev_c = c.shift(1)

    # Parkinson volatility (20d) for robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # VWAP pressure: Microstructure exhaustion signal (c - v) normalized by vol
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Overnight gap: Mean-reverting component
    overnight_gap = -(o / prev_c - 1.0)

    # Brent trend: Macro regime filter for signal gating
    brent_ret = (brent / brent.shift(1)) - 1.0
    brent_trend = EMA(brent_ret, span=60)

    # Composite alpha construction: Interaction of gap and exhaustion
    # Standardized using ZSCORE for cross-sectional consistency
    raw_signal = (ZSCORE(vwap_pressure) + ZSCORE(overnight_gap)) * ZSCORE(brent_trend.iloc[-1] if isinstance(brent_trend, pd.Series) else brent_trend)

    # Smoothing: 60-bar decay to balance signal responsiveness vs turnover
    # Low turnover is critical to minimize the 0.0025 * turnover_ann penalty
    smoothed = raw_signal.ewm(span=60, adjust=False).mean()

    # Return cross-sectional rank
    return RANK(smoothed)