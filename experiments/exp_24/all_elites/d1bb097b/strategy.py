from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Using ZSCORE for better sensitivity than fixed clipping
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Beta Residualization: Neutralize market beta for purer alpha capture
    # Extended window to 120 for higher stability in regime estimation
    beta = REGBETA(ret, mkt_ret, 120)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Using 60 days to maintain structural consistency
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity Anomaly: Abnormal turnover captures liquidity-driven alpha
    # This replaces part of the trend weight to improve B2 book performance
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 5. Volatility Dampener: Use 60-bar Parkinson range volatility
    # Reduces sensitivity to sudden intraday tail-risk spikes
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))

    # 6. Adaptive Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 7. Signal Synthesis: Combine res_ret, abnormal turnover, and overnight gap
    # Diversifying inputs to enhance idiosyncratic signal quality
    raw_signal = (0.3 * RANK(res_ret) + 0.3 * RANK(abnormal_turnover) + 0.4 * overnight_gap) * vol_dampener
    
    # 8. Recursive Smoothing: DECAYLINEAR windows extended to 360/720
    # Longer windows to stabilize rank autocorrelation and lower turnover penalty
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 360) + 0.5 * DECAYLINEAR(raw_signal, 720)) * regime_mask
    
    # Return final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_signal)