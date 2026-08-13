from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to (begin x secid) for vectorization
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures transient price discovery pressure
    price_pressure = (c - vw) / (c + 1e-9)

    # 2. Mean-Reversion: Decay-linear 20-day reversal to capture lower-frequency anomalies
    # Replaced simple rolling mean to reduce sensitivity to single-day noise
    reversal = -1.0 * DECAYLINEAR(ret, 20)

    # 3. Risk Normalization: Use EWMA of Parkinson range (high-low) for smooth volatility estimation
    parkinson_range = ((h - l) / (c + 1e-9))**2
    vol_norm = EMA(parkinson_range, 60) + 1e-9

    # 4. Integrate signals: Combine pressure and reversal using ZSCORE to balance scales
    combined_signal = (ZSCORE(price_pressure) + ZSCORE(reversal)) / vol_norm

    # 5. Residualization: Remove beta exposure to focus on idiosyncratic alpha
    # This helps ensure the ranking relies on stock-specific information
    beta = REGBETA(combined_signal, mkt, 60)
    res_signal = combined_signal - beta.shift(1) * mkt

    # 6. Final Ranking: Cross-sectional rank ensures neutral long-only exposure per bar
    return RANK(res_signal)