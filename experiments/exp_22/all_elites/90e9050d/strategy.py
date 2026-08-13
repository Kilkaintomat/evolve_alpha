from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual FX data
    
    # Calculate daily returns for momentum and risk measure
    ret = adj_c.pct_change(fill_method=None)
    
    # Liquidity proxy: absolute return per ruble turnover
    amihud = ret.abs() / (val + 1e-6)
    
    # Base momentum component
    mom = EMA(ret, 20)
    
    # Liquidity-adjusted momentum component
    # Use ZSCORE to normalize cross-sectionally, reducing impact of outliers
    liq_adj_mom = ZSCORE(mom / (EMA(amihud, 20) + 1e-9))
    
    # Tail risk dampening: divide by volatility
    # This shrinks signals in high-vol environments
    vol_damp = TS_STD(ret, 20)
    dampened_factor = liq_adj_mom / (vol_damp + 1e-9)
    
    # Macro-conditioned tilt: Interact with USDRUB trend (20-day)
    # Captures regime-specific alpha related to local FX context
    usd_trend = EMA(usdrub.pct_change(fill_method=None), 20)
    macro_factor = dampened_factor * np.sign(usd_trend)
    
    # Smoothed factor with adaptive window to balance turnover and reactivity
    # Reduced window from 40 to 20 to improve RankICIR and regime reactivity
    return DECAYLINEAR(macro_factor, 20)