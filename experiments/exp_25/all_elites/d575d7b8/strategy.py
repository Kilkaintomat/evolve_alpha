from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and range data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Parkinson range volatility: (ln(H/L)^2) / (4*ln(2))
    # Measures intraday price range as a proxy for microstructure volatility
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2))
    
    # Absolute day-over-day return to capture price displacement
    abs_ret = (c - prev_c).abs()

    # Overnight gap component: (Open - Prev Close) / Prev Close
    # Captures jump risk and systematic overnight information diffusion
    gap = (o - prev_c) / (prev_c + 1e-9)

    # Signal: Price displacement relative to intraday range plus overnight gap indicator.
    # We utilize the gap to provide a structural edge distinct from intraday range.
    # Using ZSCORE on components ensures consistent cross-sectional influence.
    raw_signal = ZSCORE(abs_ret / (parkinson + 1e-9)) + ZSCORE(gap)
    
    # Apply EMA smoothing to reduce daily churn and transaction costs.
    # 5-day window provides faster responsiveness compared to the previous 20-day window.
    smoothed = EMA(raw_signal, 5)

    # Final normalization by cross-sectional ZSCORE to ensure the signal
    # is robust to cross-sectional scale and retains unit cross-sectional variance.
    return ZSCORE(smoothed)