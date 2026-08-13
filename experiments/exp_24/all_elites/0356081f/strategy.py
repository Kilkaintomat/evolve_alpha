from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Responsive Beta-residual (60-day window) to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 60)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Corwin-Schultz Spread (60-day) for microstructure execution cost proxy
    # Captures liquidity risk more cleanly than Amihud ratio
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 3. Path Quality: Volatility-normalized trend persistence (20-day)
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-3)

    # 4. Sigmoidal Macro-Conditioned Regime Filter
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-6
    regime_mask = np.tanh((mkt_ema_fast - mkt_ema_slow) / vol_norm)

    # 5. Raw Alpha Construction
    # Re-weighted to prioritize idiosyncratic returns and microstructure costs
    raw_signal = (0.5 * RANK(idiosyncratic_ret) + 
                  0.25 * RANK(trend_consistency) - 
                  0.25 * RANK(cs_spread))

    # 6. Accelerated Smoothing: Decay windows (30/90) to improve signal timeliness
    smoothed_signal = 0.5 * DECAYLINEAR(raw_signal, 30) + 0.5 * DECAYLINEAR(raw_signal, 90)
    
    # 7. Final ranking gated by the regime-aware sigmoidal filter
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)