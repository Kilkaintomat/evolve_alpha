from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence (mean-reversion of price pressure)
    # Comparison of current price to VWAP captures immediate price discovery stress
    price_pressure = (c - vw) / (c + 1e-9)

    # 2. Reversal: 21-day mean-reversion with beta-residualization
    # Extended window reduces churn; residualized against market to ensure alpha purity
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt
    reversal = -1.0 * res_ret.rolling(21).mean()

    # 3. Risk Normalization: EWMA-smoothed Parkinson volatility
    # Using EWMA volatility ensures smoother normalization, reducing signal spikes during regime shifts
    parkinson_vol_sq = ((h - l) / (c + 1e-9))**2
    vol_norm = EMA(parkinson_vol_sq, 40) + 1e-6

    # 4. Integrate signals: Combine pressure and reversal
    # ZSCORE standardizes components before combining to prevent scaling dominated by one anomaly
    combined_signal = (ZSCORE(price_pressure) + ZSCORE(reversal)) / vol_norm

    # 5. Smoothing for turnover management
    # EMA(60) reduces churn to keep annual turnover below the penalty threshold
    smoothed_signal = EMA(combined_signal, 60)

    # 6. Cross-sectional ranking for long-only book construction
    # RANK is robust to outliers and ensures neutral exposure per bar
    return RANK(smoothed_signal)