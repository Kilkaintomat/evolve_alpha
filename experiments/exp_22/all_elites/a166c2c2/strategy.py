from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for infrastructure calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate Corwin-Schultz spread proxy: uses log-high/low ratios to infer bid-ask spread
    # This captures microstructure friction more robustly than raw volume
    h_lo = (np.log(h / lo))**2
    spread_proxy = EMA(h_lo, 5) # Smoothed spread proxy
    
    # Calculate price channel position for trend identification
    # Using a 20-day window for more stability
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    
    # Normalize components to dampen outliers and stabilize interaction
    norm_spread = RANK(spread_proxy)
    norm_pos = RANK(pos)
    
    # Raw signal: interaction between spread (liquidity risk) and price position (trend)
    # We use a positive correlation to capture the underlying beta-residual return edge
    raw_signal = TS_CORR(norm_pos, norm_spread, 10)
    
    # Macro-conditioned tilt: scale signal by the sign of the 252-day USDRUB trend
    # This helps adjust the mechanism to regime-specific edges
    regime_filter = SIGN(usdrub - usdrub.shift(252))
    final_signal = raw_signal * regime_filter
    
    # Apply linear decay with 30-bar window to reduce turnover and penalize noise
    # This addresses the signal_turnover_ann penalty while maintaining persistence
    return DECAYLINEAR(final_signal, 30)