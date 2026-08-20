from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    # Captures jump-risk and short-term mean reversion potential
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP
    # Measures institutional accumulation/distribution pressure
    flow_pressure = (c / vwap) - 1
    
    # 3. Combine signals and apply 20-day decay for persistence
    # Combining flow pressure and gaps provides a more nuanced daily signal
    raw_signal = DECAYLINEAR(flow_pressure + gap, 20)
    
    # 4. Volatility-scaling: Dampen signals in high-volatility regimes
    # Uses 20-day rolling returns volatility to scale the final output
    vol_scale = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol_scale + 1e-6)
    
    # 5. Cross-sectional ranking
    # Standardize across the pool to ensure market-neutrality
    return RANK(scaled_signal)