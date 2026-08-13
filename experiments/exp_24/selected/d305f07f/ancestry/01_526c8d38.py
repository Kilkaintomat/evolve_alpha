from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud liquidity friction with 60-day abnormal volume baseline
    # Extended window to 60d to match universe liquidity criteria for better stability
    avg_vol = vol.rolling(60).mean() + 1e-9
    abnormal_vol = vol / avg_vol
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + avg_vol * 0.01 + 1e-9)

    # 2. Residual Performance: Beta neutralization for idiosyncratic alpha isolation
    # Using a blend of horizons to capture multi-regime beta dynamics
    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # 3. Path Quality: ZSCORE range ratio as a volatility-regime dampener
    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
    path_quality = ZSCORE(range_vol_20 / (range_vol_60 + 1e-9))

    # 4. Macro Conditioning: Cross-sectional rank-based filter for FX trend
    # Replacing linear multiplier with RANK to reduce style correlation
    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
    fx_rank = RANK(fx_trend)

    # 5. Signal Synthesis: Combine illiquidity and alpha factors with longer decay
    # Increased DECAYLINEAR window from 15 to 60 to lower turnover and autocorrelation
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity * abnormal_vol), 60)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 60)
    
    # Integrate signals with path dampening and rank-based macro scaling
    raw_signal = (liquidity_factor + alpha_factor) * (1.0 - 0.5 * path_quality)
    conditioned_signal = raw_signal * (1.0 + fx_rank)
    
    # Smoothing for persistence
    smoothed = EMA(conditioned_signal, 60)

    # Final cross-sectional rank
    return RANK(smoothed)