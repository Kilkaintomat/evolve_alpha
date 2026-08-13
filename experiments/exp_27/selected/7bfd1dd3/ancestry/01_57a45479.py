from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Parkinson range vol to scale intraday pressure
    # Parkinson vol is more robust to noise than daily std dev
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Overnight information gap
    # Capturing overnight moves often ignored by purely intraday intraday models
    gap = (o / c_prev) - 1
    
    # 3. Beta Residualization to isolate idiosyncratic skill
    # Using a standard 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    
    # 4. Composite Alpha with non-linear damping
    # Damping reduces turnover by penalizing noisy extremes in the raw alpha
    raw = (intraday_pressure + gap + ZSCORE(residual))
    damped_alpha = np.sign(raw) * (np.abs(raw).pow(0.5))
    
    # 5. Temporal Smoothing
    # DECAYLINEAR(60) aligns with 126-bar fitness blocks and limits churn
    smoothed = DECAYLINEAR(damped_alpha, 60)
    
    # 6. Final cross-sectional ranking
    # RANK ensures stable input for the beta-neutral book projection
    return RANK(smoothed)