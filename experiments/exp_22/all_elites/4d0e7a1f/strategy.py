from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price-volume interplay
    # Using adj_close to handle corporate actions reliably
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate daily returns for momentum analysis
    ret = adj_c.pct_change(fill_method=None)
    
    # Liquidity proxy: absolute return per unit of ruble turnover (Amihud)
    # Adding a small constant stabilizes the ratio against low volume
    amihud = ret.abs() / (val + 1e-6)
    
    # Momentum component using 20-day EMA to smooth out short-term noise
    mom = EMA(ret, 20)
    
    # Liquidity-adjusted momentum: normalize cross-sectionally to identify 
    # stocks with strong returns relative to their liquidity constraints
    liq_adj_mom = ZSCORE(mom / (EMA(amihud, 20) + 1e-9))
    
    # Volatility dampening: scale by 20-day standard deviation 
    # to ensure the factor does not over-allocate to excessive volatility
    vol_damp = TS_STD(ret, 20)
    dampened_factor = liq_adj_mom / (vol_damp + 1e-9)
    
    # Macro-conditioning: interact with USDRUB trend (20-day EMA)
    # This captures potential regime-specific alpha related to local FX context
    usd_trend = ZSCORE(EMA(usdrub.pct_change(fill_method=None), 20))
    macro_factor = dampened_factor * usd_trend
    
    # Final factor smoothing: use DECAYLINEAR to reduce churn 
    # and satisfy turnover constraints while maintaining signal integrity
    return DECAYLINEAR(macro_factor, 20)