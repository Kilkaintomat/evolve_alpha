from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # 1. Microstructure: VWAP pressure (Close vs VWAP)
    # ZSCORE prevents outliers; normalization by price ensures scale-invariance
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Log-gap magnitude for microstructure decoupling
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Shorten beta estimation to 30 days to better track current volatility regimes
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Tail-Risk Dampening: EMA-based Parkinson volatility
    # EMA improves tail control over simple rolling windows, aiding Martin ratio
    log_range = np.log(h / (lo + 1e-9))**2
    p_vol_ema = EMA(log_range, 20)
    vol_dampener = p_vol_ema / (EMA(log_range, 60) + 1e-6)

    # 5. Alpha Assembly: Weighted combination of idiosyncratic and microstructure signals
    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 6. Smoothing: 50-day EMA to balance responsiveness and turnover
    # Reduced window size from 80 to 50 to increase reactivity to idiosyncratic alpha
    smoothed = EMA(scaled_signal, 50)

    # Return final rank for long-only book participation
    return RANK(smoothed)