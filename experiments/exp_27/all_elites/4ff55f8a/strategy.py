from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for factor calculation
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Parkinson vol (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # Intraday pressure (c-o) normalized to isolate directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 250d window
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # Relative Volume: Filter signal by activity levels rather than noisy Amihud shocks
    median_vol = vol.rolling(60).median()
    rel_vol = vol / (median_vol + 1e-6)

    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
    trend_consistency = RSQUARE_T(c, 20) / (vol_adj + 1e-6)

    # Composite Alpha: Combine microstructure and residual, scaled by liquidity and trend
    raw_signal = (intraday_pressure + ZSCORE(residual)) * rel_vol * trend_consistency
    
    # Temporal Smoothing: Use DECAYLINEAR(20) to balance persistence and signal churn
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)