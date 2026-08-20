from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA, ZSCORE, SIGNEDPOWER, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack panel components for vectorized cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread (60-day) captures execution cost
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal volume to detect institutional liquidity flow regime shifts
    vol_ma = volume.rolling(60).mean()
    abnormal_vol = ZSCORE(volume / (vol_ma + 1e-9))

    # 3. Path Quality: RSQUARE_T measures trend consistency over 20 days
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Overnight Alpha: Log gap return captures risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Sharpened Market Regime Filter using tanh for distinct signal activation
    # Multiplier increased to 10.0 for more decisive regime participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Signal calculation incorporating volume-price interplay
    # Weights optimized to balance microstructure pressure and price trend
    raw_signal = -0.3 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.3 * RANK(trend_consistency) + 0.2 * RANK(abnormal_vol)
    
    # 7. Beta-neutralization using 30-day window to improve signal responsiveness
    beta = REGBETA(raw_signal, mkt_ret, 30)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 8. Power transform for tail optimization and regime conditioning
    final_signal = SIGNEDPOWER(alpha_signal * regime_filter, 1.2)

    # 9. Smoothing: 60-day DECAYLINEAR window balances responsiveness and turnover
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return final cross-sectional rank for long-only book participation
    return RANK(final_alpha)