from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure Alpha: VWAP divergence (mean-reversion signal)
    # Captures temporary mispricing relative to volume-weighted benchmarks
    mkt_micro = (c - vw) / (vw + 1e-9)

    # 2. Macro-Regime Conditioning: sensitivity to USDRUB
    # Captures regime-dependent behavior relevant to the local market
    # Using 60-bar beta window for stable regime estimation
    macro_trend = REGBETA(c, usdrub, 60)
    signal = mkt_micro * macro_trend

    # 3. Volatility Normalization: penalize noise
    # Using ZSCORE of volatility to stabilize the suppression of high-vol junk
    vol = TS_STD(ret, 20)
    vol_scaled = signal / (vol + 1e-9)

    # 4. Liquidity-conviction gate: filter by relative turnover
    # Only trust signals where trading activity is above the recent norm
    rel_turnover = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    gated_signal = vol_scaled * rel_turnover

    # 5. Smoothing: substantially increase window to 120 bars
    # Reduces daily signal churn and aligns with target turnover thresholds
    smoothed = EMA(gated_signal, 120)

    # 6. Final cross-sectional ranking for long-only book stability
    return ZSCORE(smoothed)