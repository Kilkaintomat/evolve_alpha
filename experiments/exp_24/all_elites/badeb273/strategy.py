from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy, shortened to 40-day for faster response
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(40).mean() 

    # 2. Abnormal Volume: Relative to 40-day average, aligned with microstructure window
    abnormal_vol = vol / (TS_MEAN(vol, 40) + 1e-9)

    # 3. Path Quality: Distance to 252-day high (maintained as long-term trend anchor)
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Continuous Market Regime Filter using tanh, reduced multiplier to 15 for smoother transitions
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(15 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Raw Alpha Signal with residualization: interaction of microstructure and trend
    # Combining features to capture liquidity-conditioned reversal and trend quality
    raw_signal = -1.0 * (RANK(cs_spread) * RANK(abnormal_vol)) + 0.5 * dist_high
    beta = REGBETA(raw_signal, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 6. Apply regime filtering to the residualized alpha
    final_signal = alpha_signal * regime_filter

    # 7. Smoothing: DECAYLINEAR extended to 120, targeting turnover reduction 
    # This forces the factor to be persistent, suppressing high-frequency noise
    final_alpha = DECAYLINEAR(final_signal, 120)

    # Return final cross-sectional rank
    return RANK(final_alpha)