from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack pricing and microstructure primitives
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Normalized Amihud Liquidity
    # Use a rolling median to measure price impact per unit volume, then RANK to bound outliers
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liquid_rank = RANK(amihud)
    
    # 2. Institutional Pressure: VWAP vs Close spread
    # Captures hidden execution drift that standard return signals ignore
    vwap_spread = vwap / (c + 1e-9) - 1.0
    
    # 3. Drift Interaction: Volume-weighted drift
    # Use 5-day drift for responsiveness, standardized by liquidity rank
    vol_ma_60 = TS_MEAN(vol, 60)
    volume_weight = vol / (vol_ma_60 + 1e-9)
    short_drift = TS_SUM(ret * volume_weight, 5)
    
    # 4. Composite interaction: Combine pressure and drift
    # Use liquidity rank as a dampener to prevent excessive exposure to illiquid assets
    raw_signal = (short_drift + vwap_spread) / (liquid_rank + 1e-9)
    
    # 5. Temporal Decay: 45-bar DECAYLINEAR to enforce persistence while allowing regime adaptation
    # Shorter decay allows the signal to react faster to market regime changes
    smoothed = DECAYLINEAR(raw_signal, 45)
    
    # Final cross-sectional ranking provides a stable input for beta-neutral projection
    return RANK(smoothed)