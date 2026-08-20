from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, CORR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series and unstack to wide (begin x secid)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
    # Replaces distance-to-low to focus on structural trend health instead of price proximity
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Lead-lag Alpha: Capture liquidity-driven return propagation
    lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
    # Use sign-based mask to reduce signal volatility compared to multiplicative EMA
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_mask = np.sign(mkt_ema_fast)

    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
    # Weighted to prioritize liquidity frictions and trend persistence
    raw_signal = (-0.5 * RANK(cs_spread)) + (-0.5 * RANK(abnormal_turnover)) + (1.0 * RANK(trend_consistency)) + (0.5 * RANK(lead_lag))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 60-day DECAYLINEAR to lower turnover and stabilize rank
    # Increased window to align with turnover optimization goals and improve IC decay
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_signal)