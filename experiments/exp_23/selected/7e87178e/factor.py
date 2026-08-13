from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to capture microstructure
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure signal: Overnight gap (Open/Close ratio) captures jump risk
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
    flow_pressure = (c / (vwap + 1e-8)) - 1
    
    # 3. Liquidity-weighted normalization: Volume/Value ratio helps filter noise
    # This acts as an Amihud-style liquidity measure to strengthen signal robustness
    liq_factor = RANK(v / (val + 1e-8))
    
    # 4. Long-memory decay: Use 60-day decay to reduce signal churn (turnover optimization)
    # This stabilizes the rank-ordering and significantly decreases daily turnover
    raw_signal = DECAYLINEAR(gap + flow_pressure, 60)
    
    # 5. Volatility and liquidity-scaling: Dampen signals in high-volatility regimes
    # Normalize by 20-day rolling returns volatility to ensure stability
    vol_scale = TS_STD(ret, 20)
    scaled_signal = (raw_signal * liq_factor) / (vol_scale + 1e-8)
    
    # 6. Final cross-sectional rank: Ensure consistent market-neutral output
    return RANK(scaled_signal)