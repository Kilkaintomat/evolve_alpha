from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Institutional Flow Proxy: 15-day residualized correlation
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    flow = CORR(resid_ret, val, 15)
    
    # 2. Microstructure: Gap vs Drift decomposition
    # Capture overnight information leakage via gap and intraday friction via drift
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    
    # 3. Noise Filter: Parkinson Range Volatility (10-day)
    # Normalizing by Parkinson range focuses on intraday dispersion extremes
    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
    
    # 4. Composite Alpha Mechanism
    # Interaction of flow and microstructure residuals, weighted by inverse range vol
    raw_signal = (RANK(flow) * (overnight_gap + intraday_drift)) * RANK(noise_filter)
    
    # 5. Temporal Smoothing: 12-bar DECAYLINEAR for improved agility
    # A faster decay reduces signal inertia and improves responsiveness to regime shifts
    smoothed = DECAYLINEAR(raw_signal, 12)
    
    # 6. Final Cross-Sectional Normalization
    # ZSCORE(RANK) ensures the factor is stable for the beta-neutral projection engine
    return ZSCORE(RANK(smoothed))