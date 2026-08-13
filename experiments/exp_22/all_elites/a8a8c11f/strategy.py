from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, EMA, RANK, QUANTILE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Intraday VWAP-Close pressure
    # Use ZSCORE to normalize pressure, identifying price-mean-reversion opportunities
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk (Open/Close shift)
    # Captures overnight news impact, orthogonal to intraday trends
    overnight_gap = ZSCORE((o / c.shift(1)) - 1.0)

    # 3. Momentum trend: Use 60-day DECAYLINEAR for persistence
    # Extended window to reduce signal churn and improve persistence
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 60)

    # 4. Liquidity Filter: Amihud proxy applied as a multiplier
    # Use log to prevent extreme liquidity outliers from dominating
    amihud = np.log((np.abs(ret) / (val + 1e-9)) + 1e-9)
    liquidity_adj = RANK(-amihud) # Inverse rank: penalize high-cost, low-liquidity stocks

    # 5. Composite signal creation with additive ZSCOREs
    raw_signal = ZSCORE(trend_signal + vwap_pressure + overnight_gap)
    
    # 6. Apply liquidity adjustment and EMA smoothing to reduce turnover
    # Smoother decay (60-day EMA) to align with persistence requirements
    smoothed_signal = EMA(raw_signal * liquidity_adj, 60)

    # 7. Robustness: Dynamic quantile-based clipping (0.05, 0.95)
    # Adapts to cross-sectional distribution width changes
    q_low = smoothed_signal.quantile(0.05, axis=1)
    q_high = smoothed_signal.quantile(0.95, axis=1)
    final_factor = smoothed_signal.clip(q_low, q_high, axis=0)

    # 8. Risk-management: Scale factor by inverse 60-day volatility
    # Faster volatility window to adapt to current regime
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    return final_factor / (hist_vol + 1e-9)