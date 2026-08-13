from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary market data for microstructure and trend analysis
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Divergence: Price vs VWAP
    # This captures short-term mean-reversion tendencies (alpha)
    divergence = (c / vw.replace(0.0, np.nan)) - 1.0

    # 2. Volatility Normalization: Parkinson volatility (rolling-60)
    # Dampens the signal in high-volatility regimes where mean-reversion is less reliable
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Dynamic Trend Filter: 60-day momentum Z-score
    # Replaces binary SIGN filter with a continuous, trend-aware scaling factor
    trend_strength = ZSCORE(EMA(ret, 60))
    trend_filter = -trend_strength # Mean-revert in trend-negative environments

    # 4. Composite Alpha: Combine microstructure signal with trend-neutralizing filter
    # Using ZSCORE for each component ensures consistent cross-sectional ranking
    raw_alpha = ZSCORE(divergence * vol_scaler) * ZSCORE(trend_filter)

    # 5. Smoothing: Increased EMA window to 30 to improve persistence and lower turnover
    # This reduces the annual gross turnover (regularizer) significantly
    final_factor = EMA(raw_alpha, 30)

    return final_factor