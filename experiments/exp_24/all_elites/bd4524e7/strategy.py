from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs: High, Volume for correlation, Close and VWAP for pressure
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    c = panel["close"].unstack("secid")
    w = panel["vwap"].unstack("secid")
    
    # 1. Price-Volume Correlation: Use 20-day window to reduce noise and lower turnover
    # ZSCORE instead of RANK preserves magnitude for better discrimination
    rh = ZSCORE(h).rolling(20, min_periods=10).corr(ZSCORE(v), pairwise=False)
    
    # 2. VWAP Pressure: Measure if price is trading above/below VWAP (intraday pressure)
    # Normalizing by VWAP gives a drift factor independent of absolute price
    vwap_pressure = (c / w) - 1.0
    
    # 3. Combine: Add the pressure anomaly to the correlation signal.
    # Using positive sign as per policy_bias_correction
    factor = RANK(rh) + RANK(vwap_pressure)
    
    # 4. Smooth with a rolling sum to maintain persistence and reduce daily churn
    return TS_SUM(factor, 5)