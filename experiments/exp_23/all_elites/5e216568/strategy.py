from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SLOPE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market/pricing data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure friction: Identify divergence between close and VWAP
    # This captures liquidity pressure as a source of mean reversion
    divergence = (close - vwap) / (vwap + 1e-12)
    
    # 2. Capture divergence acceleration via SLOPE_T
    # Slope helps identify if the pricing friction is persistent or fleeting
    divergence_slope = SLOPE_T(divergence, 20)
    
    # 3. Apply heavy smoothing (60-day) to reduce signal churn/turnover penalty
    # We target higher rank autocorrelation to lower execution costs
    smoothed_signal = DECAYLINEAR(divergence_slope, 60)
    
    # 4. Beta-neutralize to isolate idiosyncratic alpha
    # This ensures the ranking is based on stock-specific skill rather than market beta
    beta = REGBETA(ret, mkt, 252)
    alpha = smoothed_signal - (beta.shift(1) * mkt)
    
    # 5. Liquidity dampening: Scale signal strength by recent turnover ratio
    # Shrinks weights for illiquid names, preserving the book from slippage pain
    liquid_alpha = alpha * turnover.rolling(20).mean()
    
    # Return the ranked cross-sectional factor
    return RANK(liquid_alpha)