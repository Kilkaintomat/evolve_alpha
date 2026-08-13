from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Price-Volume Divergence Signal: Capture mismatch between price range and turnover
    # Using (high-low)/close as a volatility proxy, correlated with turnover-weighted volume
    price_range = (h - l) / c
    adv = TS_MEAN(val, 60)
    # Divergence between price volatility and liquidity flow
    raw_signal = -1.0 * TS_CORR(price_range, adv, 20)

    # 2. Beta-Neutralization: Remove market exposure to isolate structural alpha
    # Estimate beta over a 252-day window and residualize the alpha signal
    beta = REGBETA(raw_signal, mkt, 252)
    neutral_signal = raw_signal - beta.shift(1) * mkt

    # 3. Smoothing and Regularization: Apply DECAYLINEAR to lower churn
    # 60-bar window provides a slower, more stable signal
    smoothed_signal = DECAYLINEAR(neutral_signal, 60)

    # 4. Standardize for ranking
    # Return the ranked wide factor for the long-only book
    return RANK(smoothed_signal)