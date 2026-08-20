from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, DECAYLINEAR, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant price and volume data for cross-sectional operations
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # Calculate short-term return reversal signal using 3-day delta smoothed by ZSCORE
    r = c.pct_change(fill_method=None)
    reversal_raw = -1.0 * ZSCORE(DELTA(r, 3))
    
    # Capture intraday liquidity pressure using correlation of open-to-volume
    # Use 20-day window to provide more stability than the original 10-day lookback
    liq_pressure = TS_CORR(o, v, 20)
    
    # Combine into base alpha: reversal modulated by liquidity pressure and damped by turnover
    # Inverse turnover acts as a liquidity filter identifying institutional-style footprints
    base_alpha = reversal_raw * liq_pressure * (1.0 / (turnover + 1e-6))
    
    # Apply DECAYLINEAR to smooth the output, reducing turnover penalty and increasing info horizon
    smoothed_alpha = DECAYLINEAR(base_alpha, 10)
    
    # Final scaling to ensure cross-sectional stability across the 50-stock universe
    return SCALE(smoothed_alpha)