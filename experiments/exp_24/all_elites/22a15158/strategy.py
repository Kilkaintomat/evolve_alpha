from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_c = adj_c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Overnight Alpha: Log gap return to capture overnight risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Liquidity-weighted Directional Bias
    # Captures conviction of recent moves via turnover-weighted counting
    up = (adj_c > SHIFT(adj_c, 1)).astype(float)
    dn = (adj_c < SHIFT(adj_c, 1)).astype(float)
    directional_bias = (TS_MEAN(up, 5) - TS_MEAN(dn, 5)) * turnover

    # 5. Smoother Market Regime Filter using tanh for stable transitions
    # Scaling reduced to 8 for more nuanced market participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(8 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Signal
    # Balanced weights across microstructure, gap, path, and liquidity-weighted conviction
    raw_signal = -0.2 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.3 * dist_high + 0.3 * RANK(directional_bias)
    
    # 7. Apply non-linear power transform for tail stabilization
    # 0.5 power dampens outliers to improve cross-sectional stability
    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # 8. Beta-neutralize with 60-day window
    beta = REGBETA(transformed_signal, mkt_ret, 60)
    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
    
    # 9. Apply regime filter to residualized alpha
    final_signal = alpha_signal * regime_filter

    # 10. Smoothing: DECAYLINEAR(90) reduces autocorrelation while keeping signal stable
    final_alpha = DECAYLINEAR(final_signal, 90)

    # Return final cross-sectional rank
    return RANK(final_alpha)