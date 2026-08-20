from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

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

    # 3. Enhanced Liquidity: Corwin-Schultz spread proxy with ranked Amihud interaction
    beta_cs = (np.log(high/low)**2).rolling(10).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    amihud = (ret.abs() / (val + 1e-9))
    # Apply rank transform to Amihud to prevent outlier distortion and reduce turnover
    liquidity_factor = RANK(-spread * RANK(amihud))

    # 4. Seasonal Anomaly: Month-start indicator
    is_m_start = panel.index.get_level_values('begin').day == 1
    seasonality = pd.Series(is_m_start, index=panel.index).unstack('secid')

    # 5. Regime Filter: Sigmoid market momentum dampener to avoid over-dampening
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(10.0 * mkt_mom)

    # 6. Signal Synthesis: Combined trend, gap, liquidity, and seasonality
    raw_signal = (0.3 * trend_consistency + 0.25 * overnight_gap + 0.3 * liquidity_factor + 0.15 * seasonality)

    # 7. Recursive Smoothing: Aligned with primary fitness recency to prioritize stable signals
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask

    # 8. Volatility-of-Volatility Dampener: 60-day window to capture structural regime changes
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    vol_of_vol = std_adj.rolling(60).std() / (std_adj + 1e-9)
    final_signal = smoothed_signal / (1.0 + RANK(vol_of_vol))

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)