from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price, volume and market context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Liquidity-Aware Overnight Gap: 
    # Weighting the gap by volume intensity to confirm institutional conviction.
    log_v = np.log1p(v)
    vol_intensity = log_v / EMA(log_v, 60)
    gap = ((o / c.shift(1)) - 1.0) * vol_intensity

    # 2. Parkinson Volatility: Robust intraday spread-based normalization
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    # Inverse volatility damping to favor low-dispersion regime alpha
    vol_damp = 1.0 / (EMA(parkinson, 21) + 1e-9)
    
    # 3. Momentum Component: 21-day trend for medium-term persistence
    trend = (c / c.shift(21)) - 1.0

    # 4. Composite signal creation:
    # Combining rank-transformed signals to ensure bounded distribution
    raw_signal = RANK(trend) * RANK(vol_damp) + RANK(gap)

    # 5. Beta-Residualization: 
    # Isolate idiosyncratic return to focus on stock-specific skill.
    beta = REGBETA(raw_signal, mkt_ret, 252)
    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 6. Smoothing: Use 20-bar DECAYLINEAR to reduce churn.
    # This balances responsiveness with the turnover regularizer objective.
    return DECAYLINEAR(residual_signal, 20)