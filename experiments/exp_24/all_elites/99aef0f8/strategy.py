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
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    prev_c = adj_c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Add Intraday momentum (c - vwap) to capture trend persistence
    intraday_mom = (c - vwap) / (c + 1e-9)

    # 3. Overnight Alpha: Log gap return, scaled by USDRUB trend to capture macro regime shifts
    usdrub_trend = (EMA(usdrub, 20) / EMA(usdrub, 100)) - 1.0
    gap = np.log(o / (prev_c + 1e-9)) * (1.0 + usdrub_trend)

    # 4. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 5. Smoother Market Regime Filter with reduced sensitivity
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Signal including turnover interaction to identify liquidity alpha
    raw_signal = -0.2 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.3 * dist_high + 0.3 * RANK(intraday_mom * turnover)
    
    # Apply non-linear power transform for stabilization
    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # Beta-neutralize the signal
    beta = REGBETA(transformed_signal, mkt_ret, 60)
    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
    
    # 7. Apply regime filtering to the residualized alpha
    final_signal = alpha_signal * regime_filter

    # 8. Smoothing: Reduced window (25) to balance signal persistence and turnover costs
    final_alpha = DECAYLINEAR(final_signal, 25)

    # Return final cross-sectional rank
    return RANK(final_alpha)