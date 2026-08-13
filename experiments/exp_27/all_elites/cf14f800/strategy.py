from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SCALE, TS_SUM, SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Component 1: Short-term reversal (7-day mean reversion)
    # Captures mean-reverting anomalies consistent with the 14-bar decay horizon
    c_reversal = ZSCORE(TS_SUM(c, 7) / 7 - c)
    
    # Component 2: VWAP-to-Price deviation weighted by liquidity (Volume)
    # Abnormal price pressure relative to the daily volume-weighted average price
    # Using 20-bar mean to smooth and stabilize the signal over time
    vwap_dev = (vw - c) / c
    v_pressure = ZSCORE(vwap_dev * TS_MEAN(val, 20))
    
    # Combine with balanced weighting, favoring the microstructure component
    # ZSCORE ensures stable ranking distributions and consistent signal intensity
    return c_reversal + 1.5 * v_pressure