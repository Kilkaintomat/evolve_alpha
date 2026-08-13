from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Parkinson range volatility (20d) for adaptive microstructure scaling
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # 2. Intraday pressure and overnight gap
    intraday_pressure = (c - o) / vol_adj
    overnight_gap = (o / prev_c) - 1
    
    # 3. Liquidity shock proxy
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = ZSCORE(amihud.rolling(20).mean())
    
    # 4. Beta Residualization (60d)
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # 5. Trend consistency (60d)
    trend_consistency = RSQUARE_T(c, 60)
    
    # 6. Composite Alpha with volatility-scaling to improve risk-adjusted tail performance
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
    scaled_alpha = raw_signal / (vol_adj + 1e-9)
    
    # 7. Faster temporal smoothing (20d EMA) to reduce decay horizon and turnover
    smoothed = EMA(scaled_alpha, 20)
    
    # 8. Cross-sectional ranking
    return RANK(smoothed)