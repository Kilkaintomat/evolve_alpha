from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for dividend-adjusted price trends
    c = panel['adj_close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Capture momentum with 20-bar window
    momentum = c - SHIFT(c, 20)
    
    # Macro-tilt: measure sensitivity of asset to USDRUB trend
    # This differentiates the signal from pure price-momentum
    macro_sensitivity = TS_CORR(c, mkt, 60)
    
    # Microstructure: Amihud liquidity proxy as an inverse weight
    # Lower values imply better liquidity, improving execution quality
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).mean()
    liq_adj = 1.0 / (amihud + 1e-9)
    
    # Combine momentum with macro-tilt and liquidity-weighting
    # Signal is dampened by liquidity to avoid illiquid execution traps
    volume_flow = v * momentum * macro_sensitivity * liq_adj
    
    # Smooth the flow to reduce turnover costs
    smoothed_flow = DECAYLINEAR(volume_flow, 30)
    
    # Normalize by trailing vol to handle regime risk
    vol_scale = TS_STD(smoothed_flow, 60) + 1e-9
    factor_raw = smoothed_flow / vol_scale
    
    # Return ZSCORE to keep factor stable and cross-sectionally ranked
    return ZSCORE(factor_raw)