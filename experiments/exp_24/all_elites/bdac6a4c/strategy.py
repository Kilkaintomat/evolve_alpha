from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and volume data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    prev_c = c.shift(1)
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 4. Microstructure: Overnight gap component
    gap_alpha = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))

    # 5. Continuous Regime Filter: Volatility-scaled trend strength
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(regime_strength * 3.0)  # Softer tanh for better regime coverage

    # 6. Alpha Synthesis: combine momentum, lead-lag, trend, and gap signals
    raw_signal = (0.30 * RANK(idiosyncratic_ret) + 
                  0.25 * RANK(lead_lag) + 
                  0.25 * RANK(trend_consistency) + 
                  0.20 * RANK(gap_alpha))

    # 7. Responsive Smoothing: Reduced decay windows to improve IC horizons
    sig_core = DECAYLINEAR(raw_signal, 120)
    sig_fast = DECAYLINEAR(raw_signal, 60)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_fast
    
    # Apply regime mask and volatility dampening (inverse vol)
    vol_dampener = 1.0 / (TS_STD(ret, 60) + 1e-9)
    final_signal = smoothed_signal * regime_mask * RANK(vol_dampener)

    return RANK(final_signal)