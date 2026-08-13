from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (20-day window for agility)
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(20, min_periods=10).mean()

    # 2. Institutional Flow: Abnormal turnover (20-day base)
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)

    # 3. Path Quality: Distance to VWAP (mean-reversion focus)
    dist_vwap = (c / (vwap + 1e-9)) - 1.0

    # 4. Parkinson Volatility Dampener: Intraday range volatility
    p_vol = (np.log(high / (low + 1e-9))**2).rolling(20).mean()
    vol_dampener = p_vol / (p_vol.rolling(60).mean() + 1e-9)

    # 5. Component-wise residualization: Neutralize each driver against local market beta
    def neutralize(s):
        beta = REGBETA(s, mkt_ret, 40)
        return s - (beta.shift(1) * mkt_ret)

    # Combine neutralized signals with volatility scaling
    # Individual drivers are rank-transformed for cross-sectional consistency
    raw_signal = (-0.3 * RANK(neutralize(cs_spread)) 
                  - 0.3 * RANK(neutralize(abnormal_turnover)) 
                  - 0.4 * RANK(neutralize(dist_vwap))) / (vol_dampener + 0.5)

    # 6. Regime Filter: Softened tanh (2.0) for stability during transitions
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(2.0 * (mkt_ema_fast - mkt_ema_slow))

    # 7. Final Alpha Smoothing: DECAYLINEAR(60) balances signal age and responsiveness
    final_alpha = DECAYLINEAR(raw_signal * regime_filter, 60)

    # Final cross-sectional rank for long-only book participation
    return RANK(final_alpha)