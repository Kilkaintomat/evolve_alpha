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
    value = panel['value'].unstack('secid')

    # 1. Idiosyncratic component: Beta-residual to isolate alpha
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Risk: Amihud ratio (abs_ret / value) to penalize illiquid, noisy names
    # Higher values indicate lower liquidity/higher microstructure noise
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-3)

    # 4. Sigmoidal Macro-Conditioned Regime Filter
    # Uses trend of market to define the regime, sigmoidal to avoid clipping extremes
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    vol_norm = TS_STD(mkt_ret, 60) + 1e-6
    trend_diff = (mkt_ema_fast - mkt_ema_slow) / vol_norm
    regime_mask = np.tanh(trend_diff)  # Sigmoidal mapping of market trend strength

    # 5. Raw Alpha Construction
    # Combining residual return, trend consistency, and liquidity risk penalty
    raw_signal = (0.4 * RANK(idiosyncratic_ret) + 
                  0.3 * RANK(trend_consistency) - 
                  0.3 * RANK(amihud))

    # 6. Optimized Smoothing: Increased decay windows to 252/120 to prioritize stability
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * 0.7 + DECAYLINEAR(raw_signal, 120) * 0.3
    
    # 7. Final ranking gated by the regime-aware sigmoidal filter
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)