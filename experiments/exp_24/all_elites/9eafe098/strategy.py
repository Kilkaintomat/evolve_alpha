from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Idiosyncratic component: Beta-residual to isolate alpha (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Abnormal Volume: Liquidity shock detector (20-day median)
    vol_med = vol.rolling(20).median() + 1e-9
    abnormal_vol = vol / vol_med

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-3)

    # 4. Regime Filter: Macro-conditioned market trend
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-6
    trend_diff = (mkt_ema_fast - mkt_ema_slow) / vol_norm
    regime_mask = np.tanh(trend_diff)

    # 5. Raw Alpha Construction
    # Incorporating abnormal volume to dampen crowded momentum signals
    raw_signal = (0.4 * RANK(idiosyncratic_ret) + 
                  0.3 * RANK(trend_consistency) - 
                  0.3 * RANK(abnormal_vol))

    # 6. Optimized Smoothing: Extended decay window to 252 days for long-term stability
    # This reduces signal churn to keep annual turnover below the target threshold
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 7. Final ranking gated by the regime-aware sigmoidal filter
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)