from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Normalized close-vwap divergence capturing mean reversion
    # Divergence from vwap signals short-term liquidity imbalances
    vwap = panel['vwap'].unstack('secid')
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Captures informational drift
    # Filtered by volume to ensure high-conviction gaps drive the signal
    gap = (o / (prev_c + 1e-9)) - 1.0
    gap_conviction = RANK(EMA(v, 20)) * gap

    # 3. Cross-sectional Lead-Lag: Structural market reaction
    # Caputuring correlation with lagged market moves to identify laggards
    mkt_lagged = SHIFT(mkt, 1)
    lead_lag = ret.corrwith(mkt_lagged.reindex_like(ret), axis=1)

    # 4. Parkinson-range volatility scaling
    # Longer horizon (60 days) to prevent over-penalizing volatility and reduce turnover
    parkinson_vol = (h / (l + 1e-9))**2
    vol_scale = 1.0 / (EMA(parkinson_vol, 60) + 1e-9)

    # 5. Liquidity-weighted trend momentum
    # Using volume-weighted returns filtered by turnover to exclude low-conviction noise
    vw_trend = ZSCORE(EMA(ret * v, 20) / (EMA(v, 20) + 1e-9))

    # 6. Composite signal generation
    # Target mean-reversion in pressure, momentum in trend, and gaps
    raw_signal = (-0.4 * pressure + 0.4 * vw_trend + 0.2 * gap_conviction) * vol_scale
    
    # 7. Final adaptive smoothing
    # 45-day EMA provides a balance between responsiveness and turnover constraints
    smoothed = EMA(raw_signal, 45)

    # Return RANK to enforce cross-sectional stationarity for projection-based beta-neutral book
    return RANK(smoothed)