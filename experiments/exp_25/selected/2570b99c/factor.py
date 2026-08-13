from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Calculate overnight gap (open/prev_close) vs intraday displacement (close/open)
    # Overnight gaps capture microstructure information gaps often overlooked by daily momentum
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)

    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
    # Parkinson range proxy: ln(H/L)^2
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)

    # Combine gap and momentum relative to volatility
    # This interaction prioritizes trends with high conviction (price move) relative to intraday noise
    signal = (overnight_gap + intraday_ret) / (parkinson + 1e-9)

    # EMA(8) window is chosen to balance signal responsiveness with turnover costs
    # A shorter window captures alpha faster, reducing the lag in the T+1 execution model
    smoothed_signal = EMA(signal, 8)

    # Return cross-sectional ZSCORE to normalize the factor distribution
    # This ensures the ranking is stable and respects cross-sectional constraints without liquidity bias
    return ZSCORE(smoothed_signal)