from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Parkinson volatility (60d) for robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # Abnormal volume: isolate liquidity intensity surges from noise
    vol_ma = TS_MEAN(volume, 60)
    abnormal_vol = ZSCORE(volume / (vol_ma + 1e-9))

    # Idiosyncratic component: Beta residual using 60d window to capture sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # VWAP pressure (c-v) as a proxy for microstructure execution exhaustion
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # 10-day range-normalized reversal signal: faster information capture
    reversal_10d = -1.0 * ZSCORE(c.pct_change(10) / vol_adj)

    # Composite Alpha construction: combine microstructure exhaustion and residual drift
    # Gated by abnormal volume to reduce signal-to-noise ratio in low-intensity periods
    raw_signal = (res_norm + vwap_pressure + reversal_10d) * abnormal_vol
    
    # Temporal Smoothing: 80-bar decay to minimize churn while improving responsiveness 
    # relative to the previous 120-bar slow decay.
    smoothed = DECAYLINEAR(raw_signal, 80)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)