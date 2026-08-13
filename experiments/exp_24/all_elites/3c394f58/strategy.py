from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (20-day window to capture faster microstructure friction)
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(20).mean()

    # 2. Intraday Volatility Dampener: Parkinson range normalized by 60-day average
    # Filters high-volatility, noisy names that degrade risk-adjusted returns
    p_vol = hl_ratio
    vol_dampener = p_vol / (p_vol.rolling(60).mean() + 1e-6)

    # 3. Liquidity Flow: Abnormal turnover to capture institutional activity
    turnover_mean = turnover.rolling(20).mean()
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 4. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 5. Market Regime Filter: Smoother transition using tanh(2 * ...)
    # Reduced scaling (5 -> 2) prevents binary switching
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(2 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Signal Construction
    # Combine microstructure, abnormal turnover, and path quality
    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.4 * dist_high
    
    # Beta-neutralize signals using 40-day window to decouple from microstructure window
    beta = REGBETA(raw_signal, mkt_ret, 40)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # Incorporate volatility dampener to filter noisy regimes
    final_signal = (alpha_signal * regime_filter) / (vol_dampener + 0.5)

    # 7. Smoothing: DECAYLINEAR(60) reduces signal latency while maintaining turnover control
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return final cross-sectional rank
    return RANK(final_alpha)