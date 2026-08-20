from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using a 30-day window
    # Measures intraday volatility/spread friction more rapidly
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(30).mean()

    # 2. Liquidity Flow: Abnormal turnover to capture institutional activity
    # Normalize by 20-day mean to focus on recent liquidity surges
    turnover_mean = turnover.rolling(20).mean()
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Smoother Market Regime Filter using tanh for stable transitions
    # Reduced scaling factor to 2.0 to allow for partial signal exposure during transitions
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(2.0 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Raw Alpha Signal Construction
    # Combine microstructure, flow, and trend signals
    raw_signal = -0.4 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.3 * RANK(dist_high)
    
    # Beta-neutralize the raw signal for pure factor exposure using a 45-day window
    beta = REGBETA(raw_signal, mkt_ret, 45)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha
    # This modulates the strategy exposure based on macro trends
    final_signal = alpha_signal * regime_filter

    # 7. Smoothing: DECAYLINEAR(60) reduces signal latency while maintaining rank stability
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return final cross-sectional rank
    return RANK(final_alpha)