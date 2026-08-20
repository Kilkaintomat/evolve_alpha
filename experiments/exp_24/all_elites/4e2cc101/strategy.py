from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Macro-context signals (USDRUB, Brent)
    # Trend signals to replace simple market volatility threshold
    usdrub_trend = (usdrub / usdrub.shift(20) - 1).ffill()
    brent_trend = (brent / brent.shift(20) - 1).ffill()
    macro_tilt = RANK(usdrub_trend + brent_trend)

    # 2. Microstructure: Overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = RANK(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 3. Path Quality: Parkinson-vol-normalized internal consistency
    # Use log range to measure volatility and align with RSQUARE trend
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = EMA(log_range, 60) # Switch to EMA for better tail risk control
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    # Use rank-based log transformation of abnormal turnover to stabilize weights
    abnormal_turnover = np.log(turnover / (turnover.rolling(20).mean() + 1e-9) + 1.0)
    mom = (c / c.shift(60) - 1)
    mom_weighted = RANK(mom) * RANK(abnormal_turnover)

    # 5. Adaptive Regime Filter
    # Improved sensitivity for beta-neutral performance
    mkt_trend = mkt_ret.rolling(60).mean() / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(mkt_trend * 2.5) # Increased scaling for aggressive discrimination

    # 6. Combined Alpha Synthesis
    raw_signal = (0.3 * trend_consistency + 0.3 * mom_weighted + 0.2 * overnight_gap + 0.2 * macro_tilt)
    
    # 7. Smoothing and Vol-Dampening
    # Reduced decay horizon to 150 to improve reactiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 150) * regime_mask
    
    # Dampen signal for high-volatility names using exponentially smoothed Parkinson range
    final_signal = smoothed_signal / (1.0 + RANK(parkinson))
    
    return RANK(final_signal)