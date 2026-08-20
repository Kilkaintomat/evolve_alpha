from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, CORR, RSQUARE_T, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day)
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    # Use 20-day mean to capture recent liquidity spikes
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared (20-day)
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Lead-lag Alpha
    lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 5. Macro Regime: Continuous tanh filter to refine participation
    # Provides smoother transition than binary sign-based mask
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Construction
    # Combined microstructure, liquidity, trend, and lead-lag components
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.4 * RANK(abnormal_turnover)) + (1.2 * RANK(trend_consistency)) + (0.4 * RANK(lead_lag))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 30-day TS_MEAN for responsiveness
    # Replaces 60-day DECAYLINEAR to lower turnover and improve recency
    smoothed_signal = TS_MEAN(raw_signal, 30)

    # Return final cross-sectional rank for long-only execution
    return RANK(smoothed_signal)