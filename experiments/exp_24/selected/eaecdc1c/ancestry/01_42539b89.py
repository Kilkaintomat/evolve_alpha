from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Normalize volume by rolling median to isolate abnormal trading activity
    v_norm = v / v.rolling(60).median()
    
    # Capture intraday microstructure pressure: VWAP vs midpoint divergence
    # Higher pressure suggests exhaustion or distribution
    midpoint = (h + l) / 2
    pressure = (vwap - midpoint) / (h - l + 1e-9)
    
    # Mean reversion signal components
    price_range = (h - l)
    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
    
    # Compute downside-focused volatility to scale signal intensity
    # Downside risk creates more stable signals during market drawdowns
    downside_vol = TS_STD(ret.mask(ret > 0, 0), 20)
    total_vol = TS_STD(ret, 20)
    vol_scale = (downside_vol + 0.5 * total_vol) + 1e-9
    
    # Construct final feature: combine pressure, range positioning, and volume
    # Negative pressure + historical mean reversion proxy
    base_signal = (rel_pos * pressure) / (v_norm + 1e-9)
    scaled_signal = base_signal / vol_scale
    
    # Apply linear decay filter to smooth signal while keeping it responsive to recent data
    # This replaces SMA to improve recency weighting of signal alpha
    return DECAYLINEAR(scaled_signal, 45)