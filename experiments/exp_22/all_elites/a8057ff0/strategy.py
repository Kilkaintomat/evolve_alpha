from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns into wide format (begin x secid) for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid') # Extract Brent price for macro-conditioning
    ret = panel['ret'].unstack('secid')

    # Calculate 20-day return momentum
    mom = EMA(ret, 20)

    # Calculate macro-trend component: relative change in Brent prices over 20 days
    # We use this to modulate momentum strength based on energy-sector tailwinds
    brent_trend = (brent - brent.shift(20)) / (brent.shift(20) + 1e-9)
    
    # Liquidity proxy (Amihud-style) to filter out illiquid momentum
    amihud = ret.abs() / (val + 1e-6)
    
    # Core alpha: Momentum scaled by macro-trend and adjusted for illiquidity
    # The macro-trend acts as a multiplier to prioritize momentum aligned with macro regimes
    raw_alpha = mom * (1.0 + brent_trend) / (EMA(amihud, 20) + 1e-9)
    
    # Volatility scaling to address tail-risk and improve consistency (Martin ratio)
    # We divide by trailing 20-day return volatility to ensure robust signal scaling
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    scaled_alpha = raw_alpha / (vol + 1e-9)
    
    # Apply DECAYLINEAR with a 20-day window to smooth the factor while maintaining responsiveness
    # Shortened window from 40 to 20 to improve adaptation to regime shifts
    return DECAYLINEAR(scaled_alpha, 20)