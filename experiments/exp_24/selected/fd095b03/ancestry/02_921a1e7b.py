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
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Institutional Flow: Abnormal turnover to capture liquidity shocks
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Path Quality: Volatility-normalized trend persistence (Parkinson dampening increased to 50d)
    parkinson = (np.log(high / (low + 1e-9))**2).rolling(50, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 4. Overnight Alpha: Captures information diffusion in open gaps
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Macro Regime Filter: Sharpened tanh filter (gain 6.0) for consistent participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(6.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Construction
    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.2 * RANK(trend_consistency) + 0.2 * RANK(gap)
    raw_signal = raw_signal * regime_mask

    # 7. Multi-horizon Signal Blending: Combine 60d and 90d decay to balance responsiveness and cost
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 90)
    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed_signal)