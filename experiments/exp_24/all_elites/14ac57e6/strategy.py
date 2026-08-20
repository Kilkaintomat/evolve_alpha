from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Enhanced Liquidity: Corwin-Schultz spread proxy with 60-day Amihud penalty
    beta_cs = (np.log(high/low)**2).rolling(10).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    # Use 60-day average Amihud to reduce churn and exclude illiquid spikes
    amihud = (ret.abs() / (val + 1e-9)).rolling(60, min_periods=20).mean()
    liquidity_factor = RANK(-spread * RANK(amihud))

    # 4. Seasonal Anomaly: Cyclical time-encoding replacing binary month-start
    day_of_month = panel.index.get_level_values('begin').day.to_series(index=panel.index)
    seasonality = np.sin(2 * np.pi * day_of_month / 30.0).unstack('secid')

    # 5. Regime Filter: Sigmoid market momentum dampener
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(10.0 * mkt_mom)

    # 6. Signal Synthesis: Combined trend, gap, liquidity, and seasonality
    raw_signal = (0.3 * trend_consistency + 0.25 * overnight_gap + 0.3 * liquidity_factor + 0.15 * seasonality)

    # 7. Recursive Smoothing: DECAYLINEAR(252) aligns with fitness recency
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask

    # 8. Volatility-of-Volatility Dampener: 30-day window for faster regime adaptation
    std_adj = ret.rolling(30, min_periods=10).std() + 1e-9
    vol_of_vol = std_adj.rolling(30).std() / (std_adj + 1e-9)
    final_signal = smoothed_signal / (1.0 + RANK(vol_of_vol))

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)