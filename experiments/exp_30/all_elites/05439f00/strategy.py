from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Capture microstructure friction via VWAP-Close divergence
    # Institutional execution pressure is better captured when divergence is weighted by volume
    pressure = (c / v - 1)
    relative_volume = vol / vol.rolling(60).median()
    weighted_pressure = pressure * relative_volume
    
    # 2. Overnight gap reversal (Open / Prev Close - 1)
    # Captures the structural overnight liquidity effect inherent in the MOEX hourly grid
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # 3. Combine reversal components
    # Both overnight gaps and intraday pressure are mean-reverting signals in this regime
    raw_alpha = -(overnight_gap + weighted_pressure)
    
    # 4. Low-pass filter for persistence
    # Apply DECAYLINEAR(90) to reduce high signal turnover and transaction costs
    smoothed_alpha = DECAYLINEAR(raw_alpha, 90)
    
    # 5. Final cross-sectional ZSCORE to produce the ranking
    # ZSCORE ensures stable ordinal output across the cross-section
    return ZSCORE(smoothed_alpha)