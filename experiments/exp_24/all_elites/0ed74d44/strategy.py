from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    prev_c = adj_c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection to add alpha diversity
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Smoother Market Regime Filter using tanh for stable transitions
    # Reduced scaling factor from 15 to 5 to permit more granular signal adjustment
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Raw Alpha Signal construction incorporating abnormal turnover
    # Weights normalized to emphasize new volume-based alpha
    raw_signal = -0.2 * RANK(cs_spread) + 0.3 * RANK(abnormal_turnover) + 0.5 * dist_high
    
    # Apply non-linear power transform for robustness
    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # Beta-neutralize the transformed signal
    beta = REGBETA(transformed_signal, mkt_ret, 60)
    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha
    final_signal = alpha_signal * regime_filter

    # 7. Smoothing: Reduced window from 140 to 75 to manage turnover while improving response time
    final_alpha = DECAYLINEAR(final_signal, 75)

    # Return final cross-sectional rank
    return RANK(final_alpha)