from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # Measures the distance of closing price from the daily volume-weighted average
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume Measure with non-linear dampening
    # SIGNEDPOWER(..., 0.5) reduces sensitivity to extreme volume outliers
    rel_vol = SIGNEDPOWER(vol / (TS_MEAN(vol, 60) + 1e-9), 0.5)
    
    # 3. Dynamic Alpha Interaction
    # Use a 3-bar window for market interaction to capture faster regime pivots
    lagged_mkt = mkt_ret.shift(1).rolling(3).mean()
    alpha_signal = price_pressure * rel_vol * lagged_mkt

    # 4. Dual-Decay Smoothing Mechanism
    # Shifted weights to 0.1/0.9 to favor persistence and reduce turnover costs
    fast_signal = DECAYLINEAR(alpha_signal, 5)
    slow_signal = DECAYLINEAR(alpha_signal, 80)
    combined_signal = 0.1 * fast_signal + 0.9 * slow_signal

    # 5. Final Cross-Sectional Ranking
    # Rank-based output ensures robustness to outliers and consistent book weighting
    return RANK(combined_signal)