from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA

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
    # Measures intraday volatility/spread friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Liquidity Flow: Abnormal turnover to capture institutional activity
    # Helps diversify alpha components beyond pure price-based features
    turnover_mean = turnover.rolling(20).mean()
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Smoother Market Regime Filter using tanh for stable transitions
    # Reduced scaling factor from 15 to 5 to prevent binary switching
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Raw Alpha Signal Construction
    # Incorporating abnormal turnover as a new alpha driver
    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.4 * dist_high
    
    # Beta-neutralize the raw signal for pure factor exposure
    beta = REGBETA(raw_signal, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha
    # This modulates the strategy exposure based on macro trends
    final_signal = alpha_signal * regime_filter

    # 7. Smoothing: DECAYLINEAR(60) reduces signal latency compared to 140
    # Improved agility allowing for faster updates to the cross-sectional ranking
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return final cross-sectional rank
    return RANK(final_alpha)