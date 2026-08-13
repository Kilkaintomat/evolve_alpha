from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, ZSCORE, SIGNEDPOWER, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread (60-day) for execution costs
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Institutional Flow: Abnormal volume (relative to 60-day mean)
    abnormal_vol = vol / (vol.rolling(60).mean() + 1e-9)

    # 3. Path Quality: RSQUARE_T (20-day) for trend consistency
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Overnight Alpha: Log gap return
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Sharpe Regime Filter: Tanh multiplier 10.0 for sharper activation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Alpha Assembly: Weighted combination targeting institutional signal components
    raw_signal = -0.25 * RANK(cs_spread) + 0.25 * RANK(abnormal_vol) + 0.3 * RANK(trend_consistency) + 0.2 * RANK(gap)
    
    # 7. Beta-neutralization: 30-day window for faster local regime adaptation
    beta = REGBETA(raw_signal, mkt_ret, 30)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 8. Apply filter and tail-tempering
    final_signal = SIGNEDPOWER(alpha_signal * regime_filter, 1.2)

    # 9. Smoothing: DECAYLINEAR(60) maintains agility while reducing turnover
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return cross-sectional rank
    return RANK(final_alpha)