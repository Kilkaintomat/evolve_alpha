from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives and handle unstacking
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Normalized range to capture volatility-adjusted price shifts
    # Use a wider log-based range to be less sensitive to outliers
    range_vol = (np.log(h / l).clip(lower=1e-6))
    
    # 2. Information flow: Intraday and overnight returns normalized by range
    # Intraday capture institutional execution slippage; Overnight captures sentiment gap
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    raw_signal = (intraday_ret + overnight_ret) / (range_vol + 1e-4)

    # 3. Macro regime gate: Multiply by sign of 60-day USDRUB trend to handle regime flips
    # This helps decorrelate the signal from pure momentum
    macro_trend = np.sign(usdrub - SHIFT(usdrub, 60))
    raw_signal = raw_signal * macro_trend

    # 4. Adaptive volume shock: Use 10-day EMA for more responsive abnormal volume detection
    rel_turnover = v / (EMA(v, span=10) + 1e-9)
    weighted_signal = raw_signal * rel_turnover

    # 5. Temporal smoothing (30-bar window) to focus on structural information
    smoothed = DECAYLINEAR(weighted_signal, 30)

    # 6. Rank-based stability: Final normalization to prepare for B2 beta-neutral projection
    # ZSCORE improves the robustness of the projection when applied across the cross-section
    return ZSCORE(RANK(smoothed))