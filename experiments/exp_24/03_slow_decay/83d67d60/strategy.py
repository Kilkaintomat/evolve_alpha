from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA, SIGNEDPOWER, RSQUARE_T, ZSCORE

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
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Institutional Flow: Amihud liquidity proxy (absolute return/value) to capture price impact
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()

    # 3. Path Quality: RSQUARE_T measures trend consistency over 20 days
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Overnight Alpha: Log gap return captures risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Sharpened Market Regime Filter using tanh for distinct signal activation
    # Multiplier set to 10.0 for decisive regime participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Signal calculation incorporating volatility-adjusted liquidity and price trend
    # Weights optimized to balance microstructure pressure and price trend
    raw_signal = -0.3 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.3 * RANK(trend_consistency) - 0.2 * RANK(amihud)
    
    # 7. Beta-neutralization using 128-day window to stabilize residual alpha calculations
    beta = REGBETA(raw_signal, mkt_ret, 128)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 8. Power transform for tail optimization and regime conditioning
    final_signal = SIGNEDPOWER(alpha_signal * regime_filter, 1.2)

    # 9. Smoothing: 30-day DECAYLINEAR window balances responsiveness and turnover
    # Reduced from 60 to 30 to allow faster signal decay and combat high autocorrelation
    final_alpha = DECAYLINEAR(final_signal, 30)

    # Return final cross-sectional rank for long-only book participation
    return RANK(final_alpha)