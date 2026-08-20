from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, SIGN, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and volume-weighted data for alpha
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure component: intraday price pressure
    # Residual of close relative to vwap captures liquidity-driven price distortion
    intraday_pressure = (c - vwap) / (c + 1e-9)
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 2. Combine signals with volume scaling to focus on high-conviction liquidity events
    # Combining pressure and gap with turnover ZSCORE creates a liquidity-aware reversal signal
    raw_micro = (intraday_pressure + overnight_gap) * ZSCORE(turnover)
    
    # 3. Non-linear dampening using power transform
    # SIGNEDPOWER(x, 0.5) preserves tail information better than LOG, allowing for sharper ranking
    dampened = SIGNEDPOWER(raw_micro, 0.5)
    
    # 4. Smoothing: Reduced window to 30 to improve signal responsiveness
    # Lowering the decay window reduces autocorrelation (observed to be 0.984) to more stable levels
    smoothed = DECAYLINEAR(dampened, 30)
    
    # 5. Final normalization by cross-sectional ZSCORE
    # ZSCORE ensures consistent signal distribution per bar, improving rank consistency
    return ZSCORE(smoothed)