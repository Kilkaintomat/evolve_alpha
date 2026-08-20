from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    prev_c = adj_c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    # Measures intraday volatility/spread friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Overnight Alpha: Log gap return to capture overnight risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Smoother Market Regime Filter using tanh for stable transitions
    # 60 vs 252 EMA captures long-term vs medium-term trend divergence
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(15 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Raw Alpha Signal with 60-day beta for faster residualization adaptation
    # Balanced weights: prioritizing longer-term path quality and gaps over spread
    raw_signal = -0.3 * RANK(cs_spread) + 0.3 * RANK(gap) + 0.4 * dist_high
    
    # Apply non-linear power transform to stabilize signal cross-section
    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # Beta-neutralize the transformed signal
    beta = REGBETA(transformed_signal, mkt_ret, 60)
    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha
    final_signal = alpha_signal * regime_filter

    # 7. Smoothing: DECAYLINEAR(140) maintains low turnover (autocorr ~0.99)
    final_alpha = DECAYLINEAR(final_signal, 140)

    # Return final cross-sectional rank
    return RANK(final_alpha)