from __future__ import annotations
import pandas as pd
from helper import TS_SUM, TS_STD, RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: relative price change and volume for liquidity weighting
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate continuous relative return momentum (replaces rigid binary sign)
    # ZSCORE provides cross-sectional normalization to handle varying price scales
    rel_ret = ZSCORE(c / c.shift(1) - 1.0)
    
    # Volume-weighted directional pressure measure (volume-price interaction)
    # Scaling by volume captures liquidity-driven momentum vs transient noise
    pressure = TS_SUM(v * rel_ret, 30)
    
    # Macro-regime conditioning: scale signal by the trending intensity of FX
    # This forces the factor to lean into or away from macro-driven bias
    macro_trend = (fx / fx.shift(20) - 1.0)
    conditioned_pressure = pressure * macro_trend
    
    # Normalize by trailing volatility to manage signal quality in high-variance regimes
    # EMA smoothing reduces factor turnover and aligns with information horizon
    vol_adj = EMA(TS_STD(rel_ret, 20) + 1e-9, 20)
    factor = conditioned_pressure / vol_adj
    
    # Return the cross-sectional rank of the conditioned pressure factor
    return RANK(factor)