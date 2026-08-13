from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Price momentum: Capture trend using 40-day return
    # Using 40-day provides a balance between short-term noise and long-term trend
    ret = (c / c_prev.shift(39)) - 1.0
    
    # 2. Microstructure: VWAP-price divergence as a pressure indicator
    # Divergence from VWAP indicates potential liquidity exhaustion or accumulation
    vwap_pressure = (c - vwap) / (c + 1e-9)
    
    # 3. Liquidity: Relative volume measure
    # Abnormal volume helps validate the momentum trend
    v_smooth = TS_MEAN(v, 40)
    rel_v = v / (v_smooth + 1e-9)
    
    # 4. Combination: Momentum modulated by liquidity and intraday pressure
    # Scaling momentum by both relative volume and intraday pressure
    alpha = ret * rel_v * vwap_pressure
    
    # 5. Smoothing: Use EMA to persist the signal, reducing turnover
    # Span of 40 matches our observation window for stability
    smoothed = EMA(alpha, span=40)
    
    # 6. Final normalization: ZSCORE ensures stable cross-sectional ranking
    # This prevents outliers from dominating individual days and improves consistency
    return ZSCORE(smoothed)