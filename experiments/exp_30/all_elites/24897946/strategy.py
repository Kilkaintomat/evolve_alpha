from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    # c = Close price, o = Open price, v = VWAP, h = High, l = Low
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure signal components: Overnight and Intraday reversal
    # Overnight gap return (prev close to open) and Intraday momentum (open to close)
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1
    
    # 2. Liquidity-based reversal pressure
    # Divergence between close and vwap suggests institutional execution pressure
    pressure = (c / v) - 1
    
    # Raw alpha: combine reversal components
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # 3. Volatility scaling using Parkinson range
    # High/Low ratio serves as a proxy for intraday volatility to normalize signal noise
    parkinson_vol = (h / l).rolling(20).mean()
    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
    
    # 4. Low-pass filter for signal persistence
    # DECAYLINEAR(60) reduces signal churn significantly compared to EMA(20)
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)
    
    # 5. Final cross-sectional normalization for stability
    return ZSCORE(smoothed_alpha)