from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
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
    # Use 50-day window to align with information horizon
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(50, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom = (c / c.shift(60) - 1)
    mom_weighted = RANK(mom) * RANK(abnormal_turnover)

    # 5. Adaptive Regime Filter (Smoother sensitivity)
    # Tanh(1.0) provides a more stable participation during choppy periods
    mkt_trend = mkt_ret.rolling(60).mean() / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(mkt_trend * 1.0)

    # 6. Combined Alpha Synthesis
    # Blend momentum, macro-tilt, and gaps into a single indicator
    raw_signal = (0.3 * trend_consistency + 0.3 * mom_weighted + 0.2 * overnight_gap + 0.2 * macro_tilt)
    
    # 7. Smoothing and Vol-Dampening
    # Extended decay horizon of 360 to prioritize slow-moving, high-conviction trends
    smoothed_signal = DECAYLINEAR(raw_signal, 360) * regime_mask
    
    # Dampen signal for high-volatility names using internal Parkinson volatility
    final_signal = smoothed_signal / (1.0 + RANK(parkinson.rolling(60).mean()))
    
    return RANK(final_signal)