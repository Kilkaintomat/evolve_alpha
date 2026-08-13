from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, REGBETA, EMA, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    # Measures transaction cost inefficiency; higher spread often precedes reversals
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60, min_periods=30).mean()

    # 2. Liquidity penalty and surprise: Amihud ratio and Volume shock
    vol_avg = vol.rolling(60, min_periods=30).mean() + 1e-9
    vol_surprise = vol / vol_avg
    amihud = abs(ret) / (val + 1e-6)

    # 3. Overnight Alpha: Log gap return to capture overnight risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 4. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 5. Market Regime Filter using linear EMA difference
    # Replaced tanh with linear scaling to allow for smoother signal participation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = 10 * (mkt_ema_fast - mkt_ema_slow)

    # 6. Raw Alpha Signal assembly
    # Balanced microstructure and liquidity-driven signals with residuals
    raw_signal = -0.3 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.1 * dist_high - 0.2 * RANK(amihud) + 0.2 * RANK(vol_surprise)
    beta = REGBETA(raw_signal, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 7. Apply regime filtering to the residualized alpha
    # SIGNEDPOWER removed to reduce noise magnification
    final_signal = alpha_signal * regime_filter

    # 8. Smoothing: EMA(30) to improve signal agility
    # Reduced window size to allow faster information decay and reduce autocorrelation
    final_alpha = EMA(final_signal, 30)

    # Return final cross-sectional rank
    return RANK(final_alpha)