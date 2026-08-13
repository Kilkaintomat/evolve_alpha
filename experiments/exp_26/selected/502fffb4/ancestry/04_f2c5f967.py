from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required fields and unstack to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure Pressure: Divergence of Close from VWAP
    # Use SIGNEDPOWER to prevent extreme outliers from dominating the cross-section
    raw_pressure = (c - vwap) / (c + 1e-9)
    pressure = SIGNEDPOWER(ZSCORE(raw_pressure), 0.5)

    # 2. Liquidity-weighted momentum: captures institutional flow persistence
    # Using EMA as a robust trend estimator
    vw_ret = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9))

    # 3. Overnight Gap: Sentiment based on overnight news
    # Scaled by rolling return volatility to normalize for risk regimes
    gap = (o - c_lag) / (c_lag + 1e-9)
    vol_adj = TS_STD(ret, 20)
    gap_scaled = ZSCORE(gap / (vol_adj + 1e-9))

    # 4. Composite signal construction
    # Negative pressure weight (mean reversion) + positive trend weight (momentum)
    # Weights are chosen to balance the distinct alpha drivers
    raw_factor = -0.4 * pressure + 0.4 * vw_ret + 0.2 * gap_scaled

    # 5. Signal Smoothing: Extended span to 60 for persistence
    # This directly addresses the turnover_reg penalty observed in lineage metrics
    smoothed = EMA(raw_factor, span=60)

    # 6. Final cross-sectional normalization
    # Crucial for the Beta-Neutral (B2) projection process
    return ZSCORE(smoothed)