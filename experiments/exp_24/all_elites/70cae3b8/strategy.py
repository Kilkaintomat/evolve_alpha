from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    prev_c = c.shift(1)
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) captures execution cost
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Volatility-normalized trend persistence
    # Parkinson range volatility as a normalizer for RSQUARE_T stability
    parkinson = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 4. Overnight Alpha with Volume-Change Interaction
    # Captures information diffusion; scaled by recent volume intensity to ensure liquidity
    gap = np.log(o / (prev_c + 1e-9))
    vol_change = vol / vol.rolling(5).mean()
    gap_signal = gap * (vol_change.clip(0.5, 2.0))

    # 5. Macro Regime Filter: Continuous tanh filter for participation scaling
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(5.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Construction: Composite of microstructure, trend, and gap signals
    raw_signal = -0.3 * RANK(cs_spread) - 0.2 * RANK(abnormal_turnover) + 0.2 * RANK(trend_consistency) + 0.3 * RANK(gap_signal)
    raw_signal = raw_signal * regime_mask

    # 7. Final Multi-Horizon Smoothing: Blend 30-day and 150-day DECAYLINEAR
    # Balances high-frequency signal capture with long-term cost-efficient turnover minimization
    fast_comp = DECAYLINEAR(raw_signal, 30)
    slow_comp = DECAYLINEAR(raw_signal, 150)
    smoothed_signal = 0.4 * fast_comp + 0.6 * slow_comp

    # Return final cross-sectional rank
    return RANK(smoothed_signal)