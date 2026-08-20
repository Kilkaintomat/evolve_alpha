from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # 1. Residual Return with Volume-Weighting
    # Use volume as a proxy for liquidity conviction in the return signal
    beta = REGBETA(ret, mkt, 40)
    res_ret = ret - beta.shift(1) * mkt
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    weighted_res = res_ret * vol_norm

    # 2. Refined Microstructure Signals
    overnight = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Parkinson-Range Volatility Normalization
    # Captures intraday noise consistent with microstructure anomalies
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_scaler = 1.0 / (parkinson + 1e-9)
    
    # 4. Multi-Component Assembly
    # Combine weighted residual with microstructure components, penalized by volatility
    raw_signal = (0.4 * ZSCORE(weighted_res) + 0.3 * spread + 0.3 * pressure) * vol_scaler

    # 5. Recursive Smoothing
    # Tuned windows to balance signal agility and turnover
    smoothed = EMA(EMA(raw_signal, 15), 50)

    # Final cross-sectional ranking
    return RANK(smoothed)