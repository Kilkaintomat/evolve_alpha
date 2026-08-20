from __future__ import annotations
import pandas as pd
from helper import SLOPE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adjusted close to prevent dividend/split artifacts from contaminating the trend slope
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Trend speed: 30-bar slope of close prices
    trend = SLOPE_T(c, 30)
    
    # Abnormal volume: current volume relative to 60-day baseline to gauge conviction
    avg_v = TS_MEAN(v, 60)
    abnormal_v = v / (avg_v + 1e-9)
    
    # Microstructure spread: proxy using high/low ratio to penalize noisy, illiquid price action
    # Avoid division by zero with small constant
    spread_penalty = (h / (l + 1e-9)).rolling(20).mean()
    
    # Factor assembly: Trend scaled by volume conviction, penalized by microstructure volatility
    # This moves away from pure slope towards a robust execution-aware momentum
    alpha = (trend * abnormal_v) / (spread_penalty + 1e-9)
    
    return alpha