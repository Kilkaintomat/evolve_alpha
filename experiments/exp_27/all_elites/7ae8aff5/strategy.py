from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required fields into wide format for vector calculations
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    fx = panel["usdrub"].unstack("secid")
    
    # Calculate intraday wick-range pressure (price-volume interaction)
    # Normalized by range to keep scale consistent across names
    range_val = (h - lo + 1e-12)
    wick_pressure = ((c - lo) / range_val) * (v / TS_MEAN(v, 20))
    
    # Smooth the signal to reduce noise and lower annual turnover
    smoothed_factor = EMA(wick_pressure, 10)
    
    # Integrate macro context: 20-day trend of USDRUB
    # This conditions the factor on the prevailing FX environment
    fx_trend = fx / fx.shift(20) - 1.0
    
    # Final signal acts as a macro-conditioned volume-price reversal factor
    return smoothed_factor * fx_trend