from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # 1. Price-Volume Conviction: Correlation of return and turnover
    # Captured as a 60-bar trend; identifies regimes where price moves are volume-backed
    vol_price_conviction = TS_CORR(ret, v, 60)

    # 2. Price Pressure: Normalized distance from VWAP
    # Captures temporary liquidity deviations; (C-VWAP)/C is a standard pressure metric
    price_pressure = (c - vwap) / (c + 1e-9)

    # 3. Fusion: Combine pressure with volume conviction
    # Multiplication identifies high-conviction pressure that is likely to revert
    raw_signal = ZSCORE(price_pressure) * ZSCORE(vol_price_conviction)

    # 4. Smoothing: 40-bar decay to force persistence
    # Necessary to survive T+1 execution costs and reduce churn
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 5. Ranking: Robust cross-sectional order
    # Ensures the long-only book holds the best-ranked names regardless of market distribution
    return RANK(smoothed_alpha)