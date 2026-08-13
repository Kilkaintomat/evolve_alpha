from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Gap Signal: Captures information embedded in overnight moves
    gap = (open_price / close_prev.replace(0, np.nan) - 1.0)
    
    # 2. Residual Momentum: Idiosyncratic component with lengthened decay for persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Microstructure: Normalized VWAP divergence
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 4. Path Quality Filter: Exclude names with high residual dispersion (TS_STD of residual returns)
    # This stabilizes the ranking by removing high-volatility names that contribute to noise
    res_std = TS_STD(resid_ret, 60)
    stability_mask = RANK(-res_std)

    # 5. Composite Signal Construction: Balance components
    # Combine momentum with overnight gaps and micro adjustments
    raw_signal = (momentum + 0.5 * gap - 0.2 * vwap_div) * stability_mask
    
    # 6. Smoothing: Reduce signal churn via short-term decay
    # This forces the signal to align with more persistent structural patterns
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # 7. Final cross-sectional normalization for stable long-only book weights
    return ZSCORE(smoothed_signal)