from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    
    # 1. Trend component: 60-day residual momentum (using adj_close for returns)
    ret = adj_c.pct_change(1)
    mkt = panel['mkt_ret'].unstack('secid')
    # Use 60-day window to align with momentum horizon
    from helper import REGBETA
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt
    trend = EMA(res_ret, 60)
    
    # 2. Liquidity shock: Relative turnover vs 60-day average
    # Captures microstructure shifts independent of price momentum
    med_vol = TS_MEAN(v, 60)
    rel_vol = (v / med_vol.replace(0.0, np.nan)).clip(0, 5)
    
    # 3. Volatility normalization: 20-day Parkinson range
    # Shorter window to allow dynamic weighing of noise-prone regimes
    park = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    vol_adj = 1.0 / (TS_MEAN(park, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
    
    # 4. Composite Alpha: Non-linear interaction
    # Combine trend and liquidity components, rank-normalized, scaled by volatility
    raw_signal = (RANK(trend) + RANK(rel_vol)) * vol_adj
    
    # 5. Temporal Smoothing: 60-day DecayLinear
    # Balances persistence with the need for turnover control
    return DECAYLINEAR(raw_signal, 60)