from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Robustness refinement: Normalize by Parkinson range to account for volatility
    # Parkinson range proxy (H-L) captures intraday spread; scaling by this helps dampen noise
    parkinson_vol = (h - l) / (c + 1e-9) + 1e-6
    robust_pressure = price_pressure / parkinson_vol

    # 3. Dual-decay aggregation to balance alpha response and turnover
    # Fast component (EMA 5) for responsiveness, slow (DECAYLINEAR 60) for regime trends
    fast_comp = EMA(robust_pressure, 5)
    slow_comp = DECAYLINEAR(robust_pressure, 60)
    combined_signal = 0.3 * fast_comp + 0.7 * slow_comp

    # 4. Lead-lag interaction with market returns
    # Captures beta-residual predictive power and adapts to market liquidity shocks
    lagged_mkt = mkt_ret.shift(5).rolling(10).mean()
    final_alpha = combined_signal * lagged_mkt

    # 5. Final cross-sectional ranking
    # RANK ensures a robust, distribution-agnostic signal for the long-only book
    return RANK(final_alpha)