from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, ZSCORE, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core components
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Price-VWAP Deviation (Intraday Microstructure)
    # Captures mean-reversion tendencies vs volume-weighted discovery
    dev = (c - vwap) / (c + 1e-9)
    
    # 2. Trend Component (Robust 30-day slope)
    price_trend = SLOPE_T(c, 30)
    
    # 3. Macro Lead-Lag (Decoupling from pure momentum)
    # Captures delayed response to market-wide macro shocks
    lead_lag = price_trend * RANK(mkt_ret.shift(1))

    # 4. Volatility Scaling (Structural 60-day EMA dampener)
    # Replaced 20-day mean with 60-day EMA to capture persistent volatility regimes
    range_vol = EMA(h / l, 60)
    vol_dampener = ZSCORE(range_vol)

    # 5. Composite Alpha
    # Combining trend/lead-lag with deviation signal
    raw_signal = (price_trend + lead_lag) - dev
    
    # 6. Final Signal Construction
    # Apply non-linear dampening and smooth to control turnover
    final_signal = raw_signal / (1.0 + vol_dampener)
    
    # DECAYLINEAR(15) provides responsiveness while curbing high-turnover noise
    return DECAYLINEAR(RANK(final_signal), 15)