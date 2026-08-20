from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, REGBETA, EMA, ZSCORE, SIGNEDPOWER, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread (60-day) captures execution cost
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Amihud liquidity measure for high execution cost penalty
    amihud = ZSCORE(abs(ret) / (val + 1e-6))

    # 3. Path Quality: RSQUARE_T measures trend consistency over 20 days
    # Provides a measure of signal conviction vs noise
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Overnight Alpha: Log gap return captures risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Smoother Market Regime Filter using tanh for stable transitions
    # Reduced multiplier to 5.0 to allow for more nuanced market participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Signal calculation
    # Integrate trend consistency with existing components
    raw_signal = -0.3 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.3 * RANK(trend_consistency) - 0.2 * amihud
    
    # 7. Beta-neutralization using 60-day window to maintain local sensitivity
    beta = REGBETA(raw_signal, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 8. Apply regime filter and non-linear power transform for tail optimization
    # Reduced power to 1.2 to reduce extreme concentration
    final_signal = SIGNEDPOWER(alpha_signal * regime_filter, 1.2)

    # 9. Smoothing: Reduced DECAYLINEAR window from 140 to 60 for better responsiveness
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return final cross-sectional rank
    return RANK(final_alpha)