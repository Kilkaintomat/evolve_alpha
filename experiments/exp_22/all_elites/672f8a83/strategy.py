from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields
    # c: close price, v: volume-weighted turnover (value), r: total return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Calculate volume-weighted price ratio: focuses on liquidity-validated levels
    # Adding a small epsilon constant to avoid division by zero
    volume_weighted_ratio = (lo / c) * (v / (v.rolling(60).median() + 1e-9))
    
    # Apply a 20-bar decay-weighted moving average for smoothing
    # This reduces signal noise and improves turnover (addresses high turnover in parent 1)
    smoothed_factor = DECAYLINEAR(volume_weighted_ratio, 20)
    
    # Normalize by trailing 20-day volatility to produce a risk-adjusted signal
    # This improves consistency across different volatility regimes
    vol = TS_STD(r, 20) + 1e-9
    factor = smoothed_factor / vol
    
    # Return the wide factor (begin x secid)
    return factor