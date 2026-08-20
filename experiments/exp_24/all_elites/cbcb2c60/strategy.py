from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    # Use 20-day mean to capture recent liquidity spikes
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared (20-day)
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Lead-lag Alpha (short-horizon for fast information diffusion)
    # 5-day correlation captures immediate market-relative performance
    lead_lag = CORR(ret, mkt_ret.shift(1), 5)

    # 5. Macro Regime: Continuous tanh filter to refine participation
    # Captures momentum intensity to avoid false signals in chop
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Construction: Combination of friction, flow, trend, and lead-lag
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (0.9 * RANK(trend_consistency)) + (0.4 * RANK(lead_lag))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 120-day DECAYLINEAR
    # Increased window to 120 to reduce turnover and stabilize long-only allocations
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_signal)