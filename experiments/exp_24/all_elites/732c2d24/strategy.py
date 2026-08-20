from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for efficient cross-sectional vectorized operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy with 40-day window
    # Adjusted window to 40 to better match the signal's decay horizon
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(40).mean()

    # 2. Abnormal Volume: Relative to 40-day average
    abnormal_vol = vol / (TS_MEAN(vol, 40) + 1e-9)

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Continuous Market Regime Filter using tempered tanh for smoother transitions
    # Multiplier reduced to 15 to prevent binary, noise-driven rank flipping
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(15 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Raw Alpha Signal with residualization to maintain idiosyncratic skill
    # Interaction of microstructure and trend components; Rank interaction provides stability
    raw_signal = -1.0 * (RANK(cs_spread) * RANK(abnormal_vol)) + 0.5 * dist_high
    beta = REGBETA(raw_signal, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha
    final_signal = alpha_signal * regime_filter

    # 7. Smoothing: DECAYLINEAR extended to 130 bars to ensure low signal turnover
    # Targeting autocorrelation > 0.9 to stay efficient under the regularizer
    final_alpha = DECAYLINEAR(final_signal, 130)

    # Return final cross-sectional rank
    return RANK(final_alpha)