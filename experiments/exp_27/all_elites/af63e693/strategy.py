from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T, TS_MEAN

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
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized intraday pressure using Parkinson range volatility
    # Parkinson vol (20d window instead of 60d for faster response)
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Overnight Gap and relative volume filter
    # Filter gap signals by relative volume to isolate institutionally-driven moves
    overnight_gap = (o / prev_c) - 1
    vol_ma = TS_MEAN(vol, 60)
    rel_vol = vol / (vol_ma + 1e-9)
    
    # 3. Beta Residualization to isolate idiosyncratic skill
    # 60-bar beta for faster regime adaptation
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # 4. Trend consistency check to filter noisy price action
    trend_consistency = RSQUARE_T(c, 20)
    
    # 5. Composite Alpha Construction
    # Use volume-weighted interaction to scale alpha conviction by liquidity
    # We utilize multiplicative interaction to favor signal tails and manage noise
    raw_signal = (intraday_pressure * rel_vol + overnight_gap + ZSCORE(residual)) * trend_consistency
    
    # 6. Temporal Smoothing
    # Reduced to 20 bars to improve decay and reduce lag, targeting a better information horizon
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 7. Final cross-sectional ranking
    # RANK ensures stable input for the beta-neutral book projection
    return RANK(smoothed)